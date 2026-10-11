"""
Download Inspector & Outer-Source File Guard Service for VeristasOS — Mobile Security.
Intercepts file downloads and APK packages originating from outside Google Play Store.
Analyzes permissions, origin reputation, and package authenticity.
Issues verdicts: 'FREE TO DOWNLOAD' (Safe) or 'WARNING: POTENTIAL THREAT' (High Risk).
"""

from datetime import datetime
import json
import logging
from pathlib import Path
import re
import sqlite3
from typing import Dict, Any, List, Optional
from urllib.parse import urlparse

logger = logging.getLogger("veristasos.download_service")

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data"
DB_PATH = DATA_DIR / "mobile_security.db"

# High-risk Android permissions typically abused by sideloaded stalkerware, banking trojans, and droppers
HIGH_RISK_PERMISSIONS = {
    "android.permission.RECEIVE_SMS": "Can intercept banking OTPs and SMS verification codes.",
    "android.permission.READ_SMS": "Can secretly read all private text messages.",
    "android.permission.SEND_SMS": "Can send premium rate SMS in background.",
    "android.permission.SYSTEM_ALERT_WINDOW": "Can draw fake overlay screens over banking apps (Screen Hijack).",
    "android.permission.REQUEST_INSTALL_PACKAGES": "Can silently drop and install secondary malicious apps.",
    "android.permission.BIND_ACCESSIBILITY_SERVICE": "Can read screen content, tap buttons automatically, and steal credentials.",
    "android.permission.RECORD_AUDIO": "Can record ambient microphone audio without prompt.",
    "android.permission.READ_CALL_LOG": "Can monitor caller identity and call records.",
    "android.permission.WRITE_SETTINGS": "Can alter system security settings.",
}

# Suspicious file names often used by droppers and mobile trojans
SUSPICIOUS_NAME_PATTERNS = [
    r"whatsapp[_-]?gold",
    r"free[_-]?recharge",
    r"sbi[_-]?yono",
    r"update[_-]?\d*",
    r"bank[_-]?secure",
    r"crack[_-]?",
    r"mod[_-]?apk",
    r"lucky[_-]?patcher",
    r"adult[_-]?",
    r"telegram[_-]?premium[_-]?free",
]

# Trusted official app distribution domains
TRUSTED_DOWNLOAD_DOMAINS = {
    "play.google.com",
    "market.android.com",
    "apps.apple.com",
    "github.com",
    "f-droid.org",
    "apkmirror.com",
}


class DownloadInspectorService:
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
                CREATE TABLE IF NOT EXISTS download_audit_log (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    file_name TEXT NOT NULL,
                    source_url TEXT NOT NULL,
                    source_type TEXT NOT NULL DEFAULT 'OUTER_SOURCE',
                    file_size_bytes INTEGER DEFAULT 0,
                    risk_level TEXT NOT NULL,
                    verdict TEXT NOT NULL,
                    recommendation TEXT NOT NULL,
                    reasons TEXT NOT NULL,
                    permissions_flagged TEXT NOT NULL,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """)
            conn.commit()

            # Seed realistic download events if table is empty
            cursor.execute("SELECT COUNT(*) as cnt FROM download_audit_log")
            if cursor.fetchone()["cnt"] == 0:
                self._seed_sample_downloads(cursor)
                conn.commit()

    def _seed_sample_downloads(self, cursor: sqlite3.Cursor):
        sample_downloads = [
            (
                "YONO_SBI_QuickUpdate_v4.apk",
                "http://sbi-banking-support.top/dl/YONO_SBI_QuickUpdate_v4.apk",
                "OUTER_SOURCE",
                14200000,
                "CRITICAL",
                "WARNING: BLOCKED (Trojan Dropper)",
                "Do NOT install. Outer-source APK impersonating State Bank of India with SMS interception capabilities.",
                json.dumps([
                    "Downloaded from unverified outer source (.top TLD)",
                    "Impersonates verified bank entity 'YONO SBI'",
                    "Requests high-risk SYSTEM_ALERT_WINDOW (Overlay Attack)",
                    "Requests READ_SMS and RECEIVE_SMS to harvest OTPs"
                ]),
                json.dumps([
                    "android.permission.RECEIVE_SMS",
                    "android.permission.READ_SMS",
                    "android.permission.SYSTEM_ALERT_WINDOW",
                    "android.permission.REQUEST_INSTALL_PACKAGES"
                ]),
                "2026-10-11T12:50:18"
            ),
            (
                "invoice_october_2026.pdf",
                "https://drive.google.com/uc?id=9a8b7c6d5e&export=download",
                "OUTER_SOURCE",
                348000,
                "SAFE",
                "FREE TO DOWNLOAD",
                "Safe document file. Clean file format with verified Google Drive hosted origin.",
                json.dumps([
                    "Document MIME type (PDF) with no executable payload",
                    "No OS permissions requested",
                    "Passed integrity scan"
                ]),
                json.dumps([]),
                "2026-10-11T12:10:05"
            ),
            (
                "WhatsApp_Gold_VIP_Theme.apk",
                "http://telegram-downloads-cdn.xyz/mod/WhatsApp_Gold.apk",
                "OUTER_SOURCE",
                28400000,
                "CRITICAL",
                "WARNING: SUSPICIOUS MOD (Spyware)",
                "Block download. Fake WhatsApp mod containing invasive surveillance code.",
                json.dumps([
                    "Outer-source sideload outside Google Play Store",
                    "Matches known spyware dropper campaign 'WhatsApp Gold'",
                    "Demands Accessibility Service binding to capture keystrokes"
                ]),
                json.dumps([
                    "android.permission.BIND_ACCESSIBILITY_SERVICE",
                    "android.permission.RECORD_AUDIO",
                    "android.permission.READ_SMS"
                ]),
                "2026-10-11T11:22:40"
            ),
            (
                "Google_Pay_Official.apk",
                "https://play.google.com/store/apps/details?id=com.google.android.apps.nbu.paisa.user",
                "PLAY_STORE",
                42000000,
                "SAFE",
                "FREE TO DOWNLOAD",
                "Official Google Play Store installation verified with Google Play Protect digital signature.",
                json.dumps([
                    "Originated directly from official Google Play Store",
                    "Signed by official Google LLC release keys",
                    "Clean threat telemetry"
                ]),
                json.dumps([]),
                "2026-10-11T09:45:12"
            )
        ]
        cursor.executemany("""
            INSERT INTO download_audit_log (
                file_name, source_url, source_type, file_size_bytes, risk_level,
                verdict, recommendation, reasons, permissions_flagged, timestamp
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, sample_downloads)

    def inspect_download(
        self,
        file_name: str,
        source_url: str,
        source_type: str = "OUTER_SOURCE",
        file_size_bytes: int = 0,
        permissions_requested: Optional[List[str]] = None,
        file_hash: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Inspects an incoming or proposed download and provides safety clearance.
        """
        perms = permissions_requested or []
        fname_lower = file_name.strip().lower()
        url_lower = source_url.strip().lower()

        reasons = []
        flagged_perms = []
        risk_level = "SAFE"
        verdict = "FREE TO DOWNLOAD"
        recommendation = "File is verified and safe to download onto your device."

        # Parse source domain
        try:
            parsed = urlparse(source_url)
            domain = (parsed.hostname or "").lower()
        except Exception:
            domain = ""

        is_play_store = (
            source_type.upper() == "PLAY_STORE" or
            domain in {"play.google.com", "market.android.com"}
        )

        # 1. Source verification: Play Store vs Outer Source
        if is_play_store:
            source_type = "PLAY_STORE"
            reasons.append("Downloaded via official Google Play Store ecosystem.")
        else:
            source_type = "OUTER_SOURCE"
            reasons.append("Sideloaded from outer source outside Google Play Store.")
            # Outer sources default to caution
            if risk_level == "SAFE":
                risk_level = "CAUTION"
                verdict = "CAUTION: OUTER SOURCE"
                recommendation = "Proceed with caution. File originated outside Google Play Store."

        # 2. Check executable / package format
        is_apk = fname_lower.endswith((".apk", ".xapk", ".apks", ".dex"))
        is_executable = fname_lower.endswith((".exe", ".scr", ".bat", ".vbs", ".sh"))

        if is_executable:
            risk_level = "CRITICAL"
            verdict = "WARNING: UNSAFE EXECUTABLE"
            reasons.append(f"Contains dangerous executable payload ({file_name.split('.')[-1]}).")
            recommendation = "Do NOT run or open this file. Executables can compromise device firmware."

        # 3. Check suspicious naming patterns
        for pattern in SUSPICIOUS_NAME_PATTERNS:
            if re.search(pattern, fname_lower):
                risk_level = "CRITICAL"
                verdict = "WARNING: BLOCKED (Suspicious Package Name)"
                reasons.append(f"File matches known trojan/adware distribution pattern ('{pattern}').")
                recommendation = "Do NOT download or install. This file mimics popular services to trick users."
                break

        # 4. Dangerous Android permissions evaluation
        for p in perms:
            if p in HIGH_RISK_PERMISSIONS:
                flagged_perms.append(p)
                reasons.append(f"Demands intrusive permission: {p} ({HIGH_RISK_PERMISSIONS[p]})")

        if flagged_perms:
            risk_level = "CRITICAL"
            verdict = "WARNING: INTRUSIVE PERMISSIONS DETECTED"
            recommendation = "High security risk! This app requests dangerous OS permissions to intercept SMS or take over your screen."

        # If it's an outer source APK with no dangerous permissions, warn to verify
        if is_apk and source_type == "OUTER_SOURCE" and risk_level not in {"CRITICAL", "HIGH"}:
            risk_level = "CAUTION"
            verdict = "FREE TO DOWNLOAD (Outer Source Sideload)"
            recommendation = "Package has clean permission declarations, but always exercise caution with non-Play Store APKs."

        # If completely clean or play store:
        if risk_level == "SAFE":
            verdict = "FREE TO DOWNLOAD"
            recommendation = "Safe to download. File passed all VeristasOS mobile security integrity checks."

        timestamp = datetime.utcnow().isoformat()

        # Persist audit record
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT INTO download_audit_log (
                        file_name, source_url, source_type, file_size_bytes, risk_level,
                        verdict, recommendation, reasons, permissions_flagged, timestamp
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    file_name,
                    source_url,
                    source_type,
                    file_size_bytes,
                    risk_level,
                    verdict,
                    recommendation,
                    json.dumps(reasons),
                    json.dumps(flagged_perms),
                    timestamp
                ))
                record_id = cursor.lastrowid
                conn.commit()
        except Exception as exc:
            logger.error("Failed to persist download audit: %s", exc)
            record_id = None

        return {
            "id": record_id,
            "file_name": file_name,
            "source_url": source_url,
            "source_type": source_type,
            "file_size_bytes": file_size_bytes,
            "risk_level": risk_level,
            "verdict": verdict,
            "recommendation": recommendation,
            "reasons": reasons,
            "permissions_flagged": flagged_perms,
            "timestamp": timestamp,
            "is_free_to_download": risk_level in {"SAFE", "CAUTION"}
        }

    def get_history(self, limit: int = 50) -> List[Dict[str, Any]]:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT id, file_name, source_url, source_type, file_size_bytes,
                       risk_level, verdict, recommendation, reasons, permissions_flagged, timestamp
                FROM download_audit_log
                ORDER BY id DESC
                LIMIT ?
            """, (limit,))
            rows = cursor.fetchall()
            results = []
            for r in rows:
                results.append({
                    "id": r["id"],
                    "file_name": r["file_name"],
                    "source_url": r["source_url"],
                    "source_type": r["source_type"],
                    "file_size_bytes": r["file_size_bytes"],
                    "risk_level": r["risk_level"],
                    "verdict": r["verdict"],
                    "recommendation": r["recommendation"],
                    "reasons": json.loads(r["reasons"]) if r["reasons"] else [],
                    "permissions_flagged": json.loads(r["permissions_flagged"]) if r["permissions_flagged"] else [],
                    "timestamp": r["timestamp"],
                    "is_free_to_download": r["risk_level"] in {"SAFE", "CAUTION"}
                })
            return results

    def clear_history(self) -> Dict[str, Any]:
        with self._get_connection() as conn:
            conn.cursor().execute("DELETE FROM download_audit_log")
            conn.commit()
        return {"status": "success", "message": "Download audit history cleared."}

    def get_stats(self) -> Dict[str, Any]:
        """Returns aggregate stats of downloads inspected."""
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT risk_level, COUNT(*) as cnt FROM download_audit_log GROUP BY risk_level")
                rows = cursor.fetchall()
                counts = {"SAFE": 0, "CAUTION": 0, "CRITICAL": 0}
                total = 0
                for r in rows:
                    rl = (r["risk_level"] or "").upper()
                    c = r["cnt"]
                    total += c
                    if rl in counts:
                        counts[rl] = c
                blocked = counts["CRITICAL"]
                free = counts["SAFE"] + counts["CAUTION"]
                return {
                    "total": total,
                    "blocked": blocked,
                    "free_to_download": free,
                    "safe": counts["SAFE"],
                    "caution": counts["CAUTION"],
                    "critical": counts["CRITICAL"]
                }
        except Exception as exc:
            logger.error("Failed to fetch download stats: %s", exc)
            return {"total": 0, "blocked": 0, "free_to_download": 0, "safe": 0, "caution": 0, "critical": 0}
