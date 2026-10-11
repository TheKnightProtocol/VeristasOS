"""
Device Message Scanner & Mobile Threat Analysis Service for VeristasOS — Mobile Security.
Analyzes incoming and on-device SMS/messages with permission.
Categorizes each message into:
- SECURE (Legitimate transaction, verified OTP, authentic service)
- INSECURE / THREAT (Phishing, bank KYC fraud, electricity scam, fake lottery)
- CAUTION (Unsolicited promotional, unverified sender)
"""

from datetime import datetime
import json
import logging
from pathlib import Path
import re
import sqlite3
from typing import Dict, Any, List, Optional

logger = logging.getLogger("veristasos.message_scanner_service")

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data"
DB_PATH = DATA_DIR / "mobile_security.db"

# Official Telecom Sender ID patterns (e.g., AD-HDFCBK, VK-SBIINB, BZ-ICICIB, JM-AIRTEL, AX-GOOGLE)
GOVT_BANK_SENDER_PATTERNS = [
    r"^[A-Z]{2}-HDFCBK$",
    r"^[A-Z]{2}-SBIINB$",
    r"^[A-Z]{2}-SBIPSG$",
    r"^[A-Z]{2}-ICICIB$",
    r"^[A-Z]{2}-AXISBK$",
    r"^[A-Z]{2}-PNBSMS$",
    r"^[A-Z]{2}-KOTAKB$",
    r"^[A-Z]{2}-BOBTXN$",
    r"^[A-Z]{2}-AIRTEL$",
    r"^[A-Z]{2}-JIOINF$",
    r"^[A-Z]{2}-UIDAIG$",
    r"^[A-Z]{2}-GOVIND$",
    r"^[A-Z]{2}-GOOGLE$",
    r"^[A-Z]{2}-AMAZON$",
    r"^[A-Z]{2}-SWIGGY$",
    r"^[A-Z]{2}-ZOMATO$",
]

# High-threat fraud signatures in message bodies
FRAUD_PATTERNS = [
    {
        "pattern": r"(account|yono|debit\s*card|pan\s*card|netbanking|bank\s*a/?c).*(blocked|suspended|deactivated|closed|frozen|update\s*pan|update\s*kyc)",
        "category": "Bank KYC & Account Block Threat",
        "risk": "INSECURE",
        "reason": "Uses panic extortion threatening immediate account suspension to force credential entry."
    },
    {
        "pattern": r"(electricity|power|discom|light\s*bill).*(disconnect|disconnected|cut|penalty|power\s*cut)",
        "category": "Electricity Bill Disconnection Scam",
        "risk": "INSECURE",
        "reason": "Classic electricity bill scam pretending to be DISCOM officer."
    },
    {
        "pattern": r"(won|winner|lottery|prize|kbc|lucky\s*draw|crore|lakh\s*rupee).*(claim|whatsapp|contact|call|number)",
        "category": "Lottery & Prize Scam",
        "risk": "INSECURE",
        "reason": "Unsolicited lottery / cash prize declaration designed to collect advance fee."
    },
    {
        "pattern": r"(part\s*time|work\s*from\s*home|daily\s*income|earn\s*(rs\.?|₹|\d+)).*(telegram|whatsapp|task|review)",
        "category": "Task / Part-Time Job Scam",
        "risk": "INSECURE",
        "reason": "Known Telegram crypto / task investment fraud targeting job seekers."
    },
    {
        "pattern": r"(click\s*here|update\s*here|login\s*at|visit\s*now|link).*(http[s]?://|bit\.ly|t\.co|tinyurl|top|xyz)",
        "category": "Suspicious Link in SMS",
        "risk": "INSECURE",
        "reason": "SMS contains direct web link to unverified external domain."
    },
    {
        "pattern": r"(apk|download\s*app|install\s*app).*(http[s]?://|\.apk|drive\.google)",
        "category": "Sideload Dropper SMS",
        "risk": "INSECURE",
        "reason": "Urges user to download and sideload external APK file directly via SMS."
    }
]

# Legitimate transactional indicators
LEGIT_TRANSACTION_PATTERNS = [
    r"credited with (inr|rs\.?|₹)",
    r"debited for (inr|rs\.?|₹)",
    r"a/c\s*(no\.?)?\s*x+\d+",
    r"is your otp",
    r"one time password is",
    r"do not share this otp",
    r"order\s*#?\d+\s*confirmed",
    r"delivered by",
]


class MessageScannerService:
    def __init__(self, db_path: Optional[Path] = None):
        self.db_path = db_path or DB_PATH
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _get_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self):
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS device_messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    sender TEXT NOT NULL,
                    body TEXT NOT NULL,
                    security_status TEXT NOT NULL, -- 'SECURE', 'INSECURE', 'CAUTION'
                    threat_category TEXT,
                    analysis_summary TEXT NOT NULL,
                    reasons TEXT NOT NULL,
                    extracted_links TEXT,
                    is_otp BOOLEAN DEFAULT 0,
                    app TEXT DEFAULT 'SMS',
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """)
            conn.commit()

            cursor.execute("SELECT COUNT(*) as cnt FROM device_messages")
            if cursor.fetchone()["cnt"] == 0:
                self._seed_sample_messages(cursor)
                conn.commit()

    def _seed_sample_messages(self, cursor: sqlite3.Cursor):
        sample_messages = [
            (
                "+919876543210",
                "Dear Customer, your SBI YONO account will be blocked today. Please update your PAN immediately to avoid suspension: http://sbi-kyc-update-login.com/pan",
                "INSECURE",
                "Bank KYC Phishing Scam",
                "High threat! Malicious SMS from personal mobile number pretending to be SBI with phishing link to harvest netbanking credentials.",
                json.dumps([
                    "Sent from an unverified 10-digit mobile number, not official bank header",
                    "Contains urgency & account block coercion",
                    "Direct link to deceptive phishing portal 'sbi-kyc-update-login.com'"
                ]),
                json.dumps(["http://sbi-kyc-update-login.com/pan"]),
                0,
                "SMS",
                "2026-10-11T12:54:00"
            ),
            (
                "VK-SBIINB",
                "Dear Customer, INR 4,500.00 debited from A/C XX4921 on 11-Oct-26 via UPI/Ref 6284910294. Call 1800111109 if not done by you.",
                "SECURE",
                "Official Bank Transaction Alert",
                "Verified safe. Legitimate debit notification sent from authorized Telecom header VK-SBIINB.",
                json.dumps([
                    "Authorized bank header (VK-SBIINB)",
                    "Standard RBI compliant debit alert format",
                    "Includes official toll-free bank assistance number",
                    "No suspicious web links"
                ]),
                json.dumps([]),
                0,
                "SMS",
                "2026-10-11T12:40:15"
            ),
            (
                "+918812345678",
                "Dear consumer, your electricity power will be disconnected tonight at 9:30 PM from electricity office because your previous month bill was not updated. Please immediately contact our officer at 8812345678.",
                "INSECURE",
                "Electricity Bill Disconnection Scam",
                "High threat! Well-known power cut fraud tricking users into calling cybercriminals or downloading malicious APK.",
                json.dumps([
                    "Known cyber-extortion pattern targeting domestic power consumers",
                    "Sent from personal mobile number instead of State Electricity Board",
                    "Pressures user to call unverified personal phone number immediately"
                ]),
                json.dumps([]),
                0,
                "SMS",
                "2026-10-11T12:05:22"
            ),
            (
                "AX-GOOGLE",
                "G-492194 is your Google verification code. Never share this code with anyone.",
                "SECURE",
                "Official Google 2FA OTP",
                "Verified safe. Legitimate two-factor authentication token from Google.",
                json.dumps([
                    "Authentic telecom header AX-GOOGLE",
                    "Standard Google 2FA security format",
                    "Warns user to preserve confidentiality"
                ]),
                json.dumps([]),
                1,
                "SMS",
                "2026-10-11T11:30:00"
            ),
            (
                "+917011223344",
                "Congratulations! Your mobile number won 25 Lakh Rupees in KBC Kaun Banega Crorepati WhatsApp Lucky Draw. Contact Rana Pratap Singh on WhatsApp +917011223344 to claim prize.",
                "INSECURE",
                "KBC Lottery / Advance Fee Fraud",
                "High threat! Fraudulent lottery claim designed to extort advance tax/clearance processing fees.",
                json.dumps([
                    "Deceptive lottery promise without purchase or participation",
                    "Uses personal WhatsApp number impersonation",
                    "Follows standard Nigerian/Advance Fee fraud format"
                ]),
                json.dumps([]),
                0,
                "SMS",
                "2026-10-11T10:15:45"
            ),
            (
                "AD-SWIGGY",
                "Hungry? Enjoy 50% OFF up to Rs.100 on your favorite biryani today! Use code TASTY50. Order now on Swiggy app.",
                "SECURE",
                "Verified Promotional Offer",
                "Safe promotional message from registered Swiggy commercial header.",
                json.dumps([
                    "Registered corporate sender (AD-SWIGGY)",
                    "Promotional coupon for official app",
                    "No malicious URLs or phishing payloads"
                ]),
                json.dumps([]),
                0,
                "SMS",
                "2026-10-11T09:20:10"
            )
        ]
        cursor.executemany("""
            INSERT INTO device_messages (
                sender, body, security_status, threat_category, analysis_summary,
                reasons, extracted_links, is_otp, app, timestamp
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, sample_messages)

    def analyze_single_message(self, sender: str, body: str, app: str = "SMS") -> Dict[str, Any]:
        """
        Runs digital trust and fraud analysis on a single incoming or stored message.
        """
        sender_clean = sender.strip()
        body_clean = body.strip()
        body_lower = body_clean.lower()

        # Check for extracted URLs
        urls = re.findall(r"https?://[^\s]+|bit\.ly/[^\s]+|t\.co/[^\s]+|tinyurl\.com/[^\s]+", body_clean)

        # Sender verification
        is_official_header = any(re.match(pat, sender_clean, re.IGNORECASE) for pat in GOVT_BANK_SENDER_PATTERNS)
        is_phone_number = bool(re.match(r"^(\+91|91|0)?[6-9]\d{9}$", sender_clean.replace(" ", "").replace("-", "")))

        # OTP check
        is_otp = bool(re.search(r"\b(otp|verification code|one time password|secret code)\b", body_lower))

        reasons = []
        security_status = "SECURE"
        threat_category = "Clean Communication"
        summary = "No threat signatures detected. Message appears normal and safe."

        # Check against known fraud patterns
        matched_fraud = False
        for fp in FRAUD_PATTERNS:
            if re.search(fp["pattern"], body_lower):
                security_status = "INSECURE"
                threat_category = fp["category"]
                summary = f"Flagged as {fp['category']}. {fp['reason']}"
                reasons.append(fp["reason"])
                matched_fraud = True
                break

        # Check if a 10-digit mobile number claims to be a bank
        if is_phone_number and not is_official_header:
            if re.search(r"\b(sbi|hdfc|icici|axis|pnb|bank|aadhaar|pan card|kyc)\b", body_lower):
                security_status = "INSECURE"
                threat_category = "Bank Impersonation via Mobile Number"
                summary = "High threat! Banking instructions sent from a personal mobile number instead of an authorized bank header."
                reasons.append("Legitimate Indian banks never send transaction or KYC requests from 10-digit personal mobile numbers.")

        # Check URLs in SMS
        if urls:
            if security_status == "SECURE":
                security_status = "CAUTION"
                threat_category = "Contains External Web Link"
                summary = "Message contains external web link. Exercise caution before clicking."
            reasons.append(f"Contains {len(urls)} web link(s) requiring verification.")

        # If it matches legitimate transaction patterns from official header:
        if is_official_header and not matched_fraud:
            security_status = "SECURE"
            threat_category = "Official Bank / Service Communication"
            summary = "Verified safe. Sender is authenticated by telecom authorities."
            reasons.append(f"Authenticated sender header '{sender_clean}'.")

        return {
            "sender": sender_clean,
            "body": body_clean,
            "security_status": security_status,
            "threat_category": threat_category,
            "analysis_summary": summary,
            "reasons": reasons,
            "extracted_links": urls,
            "is_otp": is_otp,
            "app": app,
            "timestamp": datetime.utcnow().isoformat()
        }

    def sync_device_messages(self, messages_data: List[Dict[str, Any]], user_name: str = "User") -> Dict[str, Any]:
        """
        Batch syncs and analyzes messages submitted by the mobile client.
        """
        analyzed_items = []
        with self._get_connection() as conn:
            cursor = conn.cursor()
            for item in messages_data:
                sender = item.get("sender", "Unknown")
                body = item.get("body", "")
                app = item.get("app", "SMS")
                analysis = self.analyze_single_message(sender, body, app)

                cursor.execute("""
                    INSERT INTO device_messages (
                        sender, body, security_status, threat_category, analysis_summary,
                        reasons, extracted_links, is_otp, app, timestamp
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    analysis["sender"],
                    analysis["body"],
                    analysis["security_status"],
                    analysis["threat_category"],
                    analysis["analysis_summary"],
                    json.dumps(analysis["reasons"]),
                    json.dumps(analysis["extracted_links"]),
                    1 if analysis["is_otp"] else 0,
                    analysis["app"],
                    analysis["timestamp"]
                ))
                analysis["id"] = cursor.lastrowid
                analyzed_items.append(analysis)
            conn.commit()

        stats = self.get_stats()
        return {
            "status": "success",
            "synced_count": len(analyzed_items),
            "stats": stats,
            "messages": analyzed_items
        }

    def get_messages(self, status_filter: Optional[str] = None, limit: int = 100) -> List[Dict[str, Any]]:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            if status_filter:
                cursor.execute("""
                    SELECT id, sender, body, security_status, threat_category,
                           analysis_summary, reasons, extracted_links, is_otp, app, timestamp
                    FROM device_messages
                    WHERE UPPER(security_status) = UPPER(?)
                    ORDER BY id DESC
                    LIMIT ?
                """, (status_filter, limit))
            else:
                cursor.execute("""
                    SELECT id, sender, body, security_status, threat_category,
                           analysis_summary, reasons, extracted_links, is_otp, app, timestamp
                    FROM device_messages
                    ORDER BY id DESC
                    LIMIT ?
                """, (limit,))

            rows = cursor.fetchall()
            results = []
            for r in rows:
                results.append({
                    "id": r["id"],
                    "sender": r["sender"],
                    "body": r["body"],
                    "security_status": r["security_status"],
                    "threat_category": r["threat_category"],
                    "analysis_summary": r["analysis_summary"],
                    "reasons": json.loads(r["reasons"]) if r["reasons"] else [],
                    "extracted_links": json.loads(r["extracted_links"]) if r["extracted_links"] else [],
                    "is_otp": bool(r["is_otp"]),
                    "app": r["app"],
                    "timestamp": r["timestamp"]
                })
            return results

    def get_stats(self) -> Dict[str, Any]:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) as total FROM device_messages")
            total = cursor.fetchone()["total"]

            cursor.execute("SELECT COUNT(*) as secure FROM device_messages WHERE security_status = 'SECURE'")
            secure = cursor.fetchone()["secure"]

            cursor.execute("SELECT COUNT(*) as insecure FROM device_messages WHERE security_status = 'INSECURE'")
            insecure = cursor.fetchone()["insecure"]

            cursor.execute("SELECT COUNT(*) as caution FROM device_messages WHERE security_status = 'CAUTION'")
            caution = cursor.fetchone()["caution"]

            return {
                "total": total,
                "secure": secure,
                "insecure": insecure,
                "caution": caution,
                "protection_score": round((secure / total * 100) if total > 0 else 100, 1)
            }

    def clear_messages(self) -> Dict[str, Any]:
        with self._get_connection() as conn:
            conn.cursor().execute("DELETE FROM device_messages")
            conn.commit()
        return {"status": "success", "message": "Device messages cleared."}
