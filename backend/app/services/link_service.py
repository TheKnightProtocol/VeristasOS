"""
Universal Link Protection & Audit Service for VeristasOS — Mobile Security.
Intercepts, checks, and audits links clicked in ANY app (WhatsApp, Chrome, Telegram, SMS).
Assigns Red (Threat), Yellow (Caution), Green (Safe) with exact timestamps.
"""

from datetime import datetime
import json
import logging
from pathlib import Path
import re
import sqlite3
from typing import Dict, Any, List, Optional
from urllib.parse import urlparse

logger = logging.getLogger("veristasos.link_service")

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data"
DB_PATH = DATA_DIR / "mobile_security.db"

# Well-known trusted domains
TRUSTED_DOMAINS = {
    "google.com", "www.google.com", "youtube.com", "www.youtube.com",
    "wikipedia.org", "en.wikipedia.org", "github.com", "microsoft.com",
    "apple.com", "amazon.in", "amazon.com", "sbi.co.in", "onlinesbi.sbi",
    "hdfcbank.com", "icicibank.com", "axisbank.com", "kotak.com", "pnbindia.in",
    "incometax.gov.in", "uidai.gov.in", "cowin.gov.in", "india.gov.in", "irctc.co.in",
    "flipkart.com", "airtel.in", "jio.com", "t.jio", "paytm.com", "phonepe.com",
    "swiggy.com", "zomato.com", "tatadigital.com", "trycloudflare.com"
}

# Suspicious TLDs frequently used for throwaway phishing & scam pages
HIGH_RISK_TLDS = {
    ".xyz", ".top", ".loan", ".click", ".work", ".gq", ".cf", ".tk", ".ml", ".ga",
    ".buzz", ".monster", ".site", ".online", ".club", ".fit", ".vip", ".cfd", ".icu",
    ".cam", ".live", ".rest", ".sbs", ".stream", ".bar"
}

# URL shorteners that obscure real destinations
URL_SHORTENERS = {"bit.ly", "tinyurl.com", "t.co", "cutt.ly", "is.gd", "rb.gy", "goo.gl", "ow.ly"}

# Phishing / Fraud keyword indicators in domain or path
SCAM_KEYWORDS = [
    "sbi-kyc", "yono-update", "aadhaar-verify", "pan-link", "free-recharge",
    "lottery-winner", "part-time-job", "telegram-task", "otp-verify", "bank-secure",
    "account-blocked", "claim-bonus", "crypto-double", "customs-clearance", "electricity-bill",
    "kyc-update", "axis-kyc", "hdfc-kyc", "icici-update", "paytm-kyc", "cashback-claim",
    "win-prize", "survey-reward", "loan-approval", "instant-loan", "apk-download", "mod-apk",
    "netbanking-login", "bill-desk-pay"
]


class LinkService:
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
                CREATE TABLE IF NOT EXISTS link_audit_log (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    url TEXT NOT NULL,
                    domain TEXT NOT NULL,
                    source_app TEXT NOT NULL DEFAULT 'WhatsApp',
                    risk_level TEXT NOT NULL,
                    verdict TEXT NOT NULL,
                    reasons TEXT NOT NULL,
                    user_name TEXT NOT NULL DEFAULT 'User',
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """)
            conn.commit()
            
            cursor.execute("SELECT COUNT(*) as cnt FROM link_audit_log")
            # Real live data mode: do not seed dummy links
            conn.commit()

    def _seed_sample_links(self, cursor: sqlite3.Cursor):
        sample_links = [
            (
                "http://sbi-kyc-update-login.com/verify-pan",
                "sbi-kyc-update-login.com",
                "SMS",
                "RED",
                "Phishing / Bank Credential Theft",
                json.dumps(["Brand impersonation (SBI)", "Suspicious unverified domain", "Pan & NetBanking credential harvester"]),
                "Rishi",
                "2026-10-11T12:55:10"
            ),
            (
                "https://bit.ly/claim-5000-diwali-gift",
                "bit.ly",
                "WhatsApp",
                "YELLOW",
                "Suspicious Shortened Link",
                json.dumps(["Hidden redirect shortener", "Gifts/Bonus claim pattern", "Unverified origin"]),
                "Rishi",
                "2026-10-11T12:42:30"
            ),
            (
                "https://en.wikipedia.org/wiki/Phishing",
                "wikipedia.org",
                "Chrome",
                "GREEN",
                "Safe / Verified Domain",
                json.dumps(["Trusted educational domain", "Valid HTTPS encryption", "Clean reputation score 100/100"]),
                "Rishi",
                "2026-10-11T12:15:00"
            ),
            (
                "http://free-recharge-offer.top/jio-5g",
                "free-recharge-offer.top",
                "Telegram",
                "RED",
                "Malicious Scam / Fake Offer",
                json.dumps(["Dangerous .top TLD", "Deceptive free recharge scam", "Aggressive ad fraud redirects"]),
                "Rishi",
                "2026-10-11T11:48:22"
            ),
            (
                "https://github.com/veristasos",
                "github.com",
                "Chrome",
                "GREEN",
                "Safe / Verified Domain",
                json.dumps(["Known reputable developer platform", "No security alerts"]),
                "Rishi",
                "2026-10-11T10:30:15"
            ),
        ]
        cursor.executemany("""
            INSERT INTO link_audit_log (url, domain, source_app, risk_level, verdict, reasons, user_name, timestamp)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, sample_links)

    def evaluate_url(self, url: str) -> Dict[str, Any]:
        """Analyzes a URL for digital trust, phishing, typosquatting, and malware."""
        raw_url = url.strip()
        if not raw_url.startswith(("http://", "https://")):
            raw_url = "https://" + raw_url

        try:
            parsed = urlparse(raw_url)
            domain = (parsed.hostname or "").lower()
            path = parsed.path.lower()
        except Exception:
            domain = raw_url
            path = ""

        reasons = []
        risk_level = "GREEN"
        verdict = "Safe to visit"

        # 1. IP Address Host Check
        ip_pattern = r"^(\d{1,3}\.){3}\d{1,3}$"
        if re.match(ip_pattern, domain):
            risk_level = "RED"
            reasons.append("Raw IP address used instead of legitimate domain name.")
            verdict = "Dangerous: Direct IP Link"

        # 2. Known Trusted Domains
        domain_parts = domain.split(".")
        root_domain = ".".join(domain_parts[-2:]) if len(domain_parts) >= 2 else domain

        if domain in TRUSTED_DOMAINS or root_domain in TRUSTED_DOMAINS:
            reasons.append("Recognized high-trust verified destination.")
            risk_level = "GREEN"
            verdict = "Safe / Verified Destination"
            return {
                "url": url,
                "domain": domain,
                "risk_level": risk_level,
                "verdict": verdict,
                "reasons": reasons,
            }

        # 3. Phishing Keywords Check
        combined_text = f"{domain} {path}".lower()
        for kw in SCAM_KEYWORDS:
            if kw in combined_text:
                risk_level = "RED"
                reasons.append(f"Contains high-risk fraud trigger term '{kw}'.")
                verdict = "Blocked: Known Phishing Pattern"

        # 4. URL Shortener Check & Deep Redirect Unshortening
        resolved_url = None
        if domain in URL_SHORTENERS:
            try:
                import urllib.request
                req = urllib.request.Request(
                    raw_url,
                    headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) VeristasOS-LinkShield/1.0"}
                )
                with urllib.request.urlopen(req, timeout=2.5) as resp:
                    resolved_url = resp.geturl()
            except Exception:
                pass

            if resolved_url and resolved_url != raw_url:
                try:
                    res_parsed = urlparse(resolved_url)
                    res_domain = (res_parsed.hostname or "").lower()
                    res_path = res_parsed.path.lower()
                    reasons.append(f"Shortened link unmasked to: '{resolved_url[:60]}...'")

                    # Check resolved destination against scam patterns
                    res_combined = f"{res_domain} {res_path}".lower()
                    if any(kw in res_combined for kw in SCAM_KEYWORDS) or any(res_domain.endswith(t) for t in HIGH_RISK_TLDS):
                        risk_level = "RED"
                        verdict = f"Blocked: Shortener redirects to malicious target ({res_domain})"
                        reasons.append(f"Destination domain '{res_domain}' is flagged for phishing.")
                    elif res_domain in TRUSTED_DOMAINS:
                        if risk_level != "RED":
                            risk_level = "GREEN"
                            verdict = f"Safe: Redirects to verified site ({res_domain})"
                    else:
                        if risk_level != "RED":
                            risk_level = "YELLOW"
                            verdict = "Caution: Obscured Shortened URL"
                except Exception:
                    if risk_level != "RED":
                        risk_level = "YELLOW"
                        verdict = "Caution: Obscured Shortened URL"
            else:
                if risk_level != "RED":
                    risk_level = "YELLOW"
                    verdict = "Caution: Obscured Shortened URL"
                reasons.append("URL shortener obscures destination.")

        # 5. Suspicious TLD Check
        for tld in HIGH_RISK_TLDS:
            if domain.endswith(tld):
                if risk_level != "RED":
                    risk_level = "YELLOW"
                    verdict = "Caution: High-Risk TLD"
                reasons.append(f"Registered on high-abuse top-level domain '{tld}'.")

        # 6. Typosquatting heuristics
        if any(brand in domain for brand in ["sbi", "hdfc", "icici", "paytm", "phonepe", "google", "amazon", "netflix"]):
            if root_domain not in TRUSTED_DOMAINS:
                risk_level = "RED"
                reasons.append("Brand name detected on unverified third-party domain (Typosquatting/Impersonation).")
                verdict = "Critical: Fake Brand Domain"

        if not reasons:
            reasons.append("No active blacklist or malicious signatures detected.")

        return {
            "url": url,
            "domain": domain,
            "risk_level": risk_level,
            "verdict": verdict,
            "reasons": reasons,
        }

    def check_and_log_link(
        self,
        url: str,
        source_app: str = "WhatsApp",
        user_name: str = "User",
    ) -> Dict[str, Any]:
        """Evaluates a clicked link and stores it in the persistent audit timeline without duplicates."""
        clean_url = url.strip()
        while clean_url.endswith((".", ",", ")", "]", ">", ";", "!", "\"", "'")):
            clean_url = clean_url[:-1]

        if len(clean_url) < 10 or clean_url.endswith("..."):
            return {
                "id": 0,
                "url": url,
                "domain": "invalid",
                "source_app": source_app,
                "risk_level": "GREEN",
                "verdict": "Invalid / Truncated Link",
                "reasons": ["URL was incomplete or truncated."],
                "timestamp": datetime.utcnow().isoformat(),
            }

        analysis = self.evaluate_url(clean_url)
        now_iso = datetime.utcnow().isoformat()

        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT id FROM link_audit_log WHERE url = ?", (clean_url,))
                existing = cursor.fetchone()
                if existing:
                    log_id = existing["id"]
                    cursor.execute("""
                        UPDATE link_audit_log
                        SET timestamp = ?, source_app = ?, risk_level = ?, verdict = ?, reasons = ?, user_name = ?
                        WHERE id = ?
                    """, (
                        now_iso,
                        source_app,
                        analysis["risk_level"],
                        analysis["verdict"],
                        json.dumps(analysis["reasons"]),
                        user_name,
                        log_id
                    ))
                else:
                    cursor.execute("""
                        INSERT INTO link_audit_log (url, domain, source_app, risk_level, verdict, reasons, user_name, timestamp)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        clean_url,
                        analysis["domain"],
                        source_app,
                        analysis["risk_level"],
                        analysis["verdict"],
                        json.dumps(analysis["reasons"]),
                        user_name,
                        now_iso,
                    ))
                    log_id = cursor.lastrowid
                conn.commit()
        except Exception as exc:
            logger.error("Failed to persist link audit log: %s", exc)
            log_id = 0

        return {
            "id": log_id,
            "url": clean_url,
            "domain": analysis["domain"],
            "source_app": source_app,
            "risk_level": analysis["risk_level"],
            "verdict": analysis["verdict"],
            "reasons": analysis["reasons"],
            "timestamp": now_iso,
        }

    def get_link_history(self, limit: int = 50, user_name: Optional[str] = None) -> List[Dict[str, Any]]:
        """Retrieves chronological timeline of all links checked across the phone."""
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                if user_name:
                    cursor.execute("""
                        SELECT id, url, domain, source_app, risk_level, verdict, reasons, user_name, timestamp
                        FROM link_audit_log
                        WHERE user_name = ?
                        ORDER BY timestamp DESC, id DESC
                        LIMIT ?
                    """, (user_name, limit))
                else:
                    cursor.execute("""
                        SELECT id, url, domain, source_app, risk_level, verdict, reasons, user_name, timestamp
                        FROM link_audit_log
                        ORDER BY timestamp DESC, id DESC
                        LIMIT ?
                    """, (limit,))
                rows = cursor.fetchall()
                result = []
                for r in rows:
                    try:
                        reasons_list = json.loads(r["reasons"])
                    except Exception:
                        reasons_list = [r["reasons"]]
                    result.append({
                        "id": r["id"],
                        "url": r["url"],
                        "domain": r["domain"],
                        "source_app": r["source_app"],
                        "risk_level": r["risk_level"],
                        "verdict": r["verdict"],
                        "reasons": reasons_list,
                        "user_name": r["user_name"],
                        "timestamp": r["timestamp"],
                    })
                return result
        except Exception as exc:
            logger.error("Error retrieving link history: %s", exc)
            return []

    def clear_link_history(self) -> bool:
        try:
            with self._get_connection() as conn:
                conn.execute("DELETE FROM link_audit_log")
                conn.commit()
            return True
        except Exception:
            return False


    def get_stats(self) -> Dict[str, Any]:
        """Returns aggregate stats of links checked."""
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT risk_level, COUNT(*) as cnt FROM link_audit_log GROUP BY risk_level")
                rows = cursor.fetchall()
                counts = {"RED": 0, "YELLOW": 0, "GREEN": 0}
                total = 0
                for r in rows:
                    rl = (r["risk_level"] or "").upper()
                    c = r["cnt"]
                    total += c
                    if rl in counts:
                        counts[rl] = c
                return {
                    "total": total,
                    "red": counts["RED"],
                    "yellow": counts["YELLOW"],
                    "green": counts["GREEN"]
                }
        except Exception as exc:
            logger.error("Failed to fetch link stats: %s", exc)
            return {"total": 0, "red": 0, "yellow": 0, "green": 0}


link_service_instance = LinkService()
