"""
Email Service Layer for VeristasOS — Your AI Saathi.
Supports Real Live Gmail Sync (via IMAP with Google App Password)
and runs Trust Firewall threat evaluations on all incoming communications.
Falls back to demo emails if live Gmail is not yet configured.
"""

import email
from email.header import decode_header
import imaplib
import json
import logging
import os
import re
from typing import Dict, Any, List, Optional
from .trust_firewall import TrustFirewall
from app.services.laya_service import laya_service_instance

logger = logging.getLogger("veristasos.email_service")


def clean_header_str(val: Any) -> str:
    """Decodes MIME encoded headers (UTF-8, ISO-8859-1, etc.)."""
    if not val:
        return ""
    try:
        decoded_parts = decode_header(val)
        result = []
        for part, encoding in decoded_parts:
            if isinstance(part, bytes):
                result.append(part.decode(encoding or "utf-8", errors="replace"))
            else:
                result.append(str(part))
        return "".join(result).strip()
    except Exception:
        return str(val).strip()


class EmailService:
    def __init__(self, data_path: str = None, user_mode: str = "Adult"):
        if data_path is None:
            curr = os.path.dirname(os.path.abspath(__file__))
            for _ in range(4):
                candidate = os.path.join(curr, "data", "demo_emails.json")
                if os.path.exists(candidate):
                    data_path = candidate
                    break
                curr = os.path.dirname(curr)
            if not data_path:
                data_path = os.path.join(os.getcwd(), "data", "demo_emails.json")
        self.data_path = data_path
        self.firewall = TrustFirewall(user_mode=user_mode)
        self.demo_emails = self._load_demo_emails()

        # Real Live Gmail state
        self.is_connected = False
        self.connected_email: Optional[str] = None
        self._app_password: Optional[str] = None
        self.live_emails_cache: List[Dict[str, Any]] = []
        self.last_sync_timestamp: Optional[str] = None

    def set_user_mode(self, mode: str):
        self.firewall.set_user_mode(mode)

    def _load_demo_emails(self) -> List[Dict[str, Any]]:
        if os.path.exists(self.data_path):
            try:
                with open(self.data_path, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass
        return []

    def connect_gmail(self, email_address: str, app_password: str) -> Dict[str, Any]:
        """
        Connects and authenticates with Gmail IMAP server using Google App Password.
        """
        clean_email = email_address.strip()
        clean_password = app_password.strip().replace(" ", "")

        if not clean_email or not clean_password:
            return {"status": "error", "message": "Email address and App Password are required."}

        try:
            # Connect over SSL to imap.gmail.com:993
            mail = imaplib.IMAP4_SSL("imap.gmail.com", 993)
            mail.login(clean_email, clean_password)
            mail.select("INBOX", readonly=True)
            mail.logout()

            self.is_connected = True
            self.connected_email = clean_email
            self._app_password = clean_password

            # Immediately perform initial sync
            self.sync_gmail(limit=20)

            return {
                "status": "success",
                "connected_email": clean_email,
                "message": f"Successfully connected to Gmail account {clean_email}.",
                "synced_count": len(self.live_emails_cache),
            }
        except imaplib.IMAP4.error as imap_err:
            logger.error("Gmail IMAP auth failed: %s", imap_err)
            return {
                "status": "error",
                "message": (
                    "Gmail login failed. Please ensure 2-Step Verification is ON "
                    "and use a 16-character 'Google App Password' from your Google Account "
                    "(Security > App Passwords), NOT your normal account password."
                ),
            }
        except Exception as exc:
            logger.error("Gmail connection exception: %s", exc)
            return {"status": "error", "message": f"Connection error: {exc}"}

    def disconnect_gmail(self) -> Dict[str, Any]:
        self.is_connected = False
        self.connected_email = None
        self._app_password = None
        self.live_emails_cache = []
        return {"status": "success", "message": "Gmail account disconnected. Switched back to demo sandbox."}

    def sync_gmail(self, limit: int = 20) -> List[Dict[str, Any]]:
        """
        Fetches latest incoming emails from live Gmail INBOX and runs Trust Firewall on them.
        """
        if not self.is_connected or not self.connected_email or not self._app_password:
            return []

        fetched_emails = []
        try:
            mail = imaplib.IMAP4_SSL("imap.gmail.com", 993)
            mail.login(self.connected_email, self._app_password)
            mail.select("INBOX", readonly=True)

            status, msg_ids = mail.search(None, "ALL")
            if status != "OK" or not msg_ids[0]:
                mail.logout()
                return []

            id_list = msg_ids[0].split()
            # Fetch latest `limit` messages in reverse chronological order
            latest_ids = id_list[-limit:]
            latest_ids.reverse()

            for seq_id in latest_ids:
                try:
                    res, data = mail.fetch(seq_id, "(RFC822)")
                    if res != "OK" or not data:
                        continue

                    raw_email = data[0][1]
                    msg = email.message_from_bytes(raw_email)

                    subject = clean_header_str(msg.get("Subject", "(No Subject)"))
                    from_header = clean_header_str(msg.get("From", "Unknown Sender"))
                    date_header = clean_header_str(msg.get("Date", ""))

                    # Parse sender name and email
                    sender_name = from_header
                    sender_email = from_header
                    match = re.search(r"<([^>]+)>", from_header)
                    if match:
                        sender_email = match.group(1)
                        sender_name = from_header.split("<")[0].strip().strip('"')

                    # Extract body text
                    body = ""
                    if msg.is_multipart():
                        for part in msg.walk():
                            content_type = part.get_content_type()
                            content_disposition = str(part.get("Content-Disposition"))
                            if content_type == "text/plain" and "attachment" not in content_disposition:
                                try:
                                    payload = part.get_payload(decode=True)
                                    if payload:
                                        body = payload.decode(part.get_content_charset() or "utf-8", errors="replace")
                                        break
                                except Exception:
                                    pass
                        if not body:  # fallback to text/html
                            for part in msg.walk():
                                if part.get_content_type() == "text/html":
                                    try:
                                        payload = part.get_payload(decode=True)
                                        if payload:
                                            raw_html = payload.decode(part.get_content_charset() or "utf-8", errors="replace")
                                            body = re.sub(r"<[^>]+>", " ", raw_html)[:1500]
                                            break
                                    except Exception:
                                        pass
                    else:
                        payload = msg.get_payload(decode=True)
                        if payload:
                            body = payload.decode(msg.get_content_charset() or "utf-8", errors="replace")

                    body_clean = body.strip()[:2000] if body else "(No text body preview)"
                    email_id = f"live_{seq_id.decode()}"

                    fetched_emails.append({
                        "id": email_id,
                        "subject": subject,
                        "sender": sender_email,
                        "sender_name": sender_name,
                        "date": date_header,
                        "body": body_clean,
                        "is_live": True,
                        "proposed_action": "summarize_email",
                    })
                except Exception as inner_exc:
                    logger.warning("Error parsing email ID %s: %s", seq_id, inner_exc)
                    continue

            mail.logout()

            from datetime import datetime
            self.last_sync_timestamp = datetime.utcnow().isoformat()
            self.live_emails_cache = fetched_emails
            return self.get_inbox()
        except Exception as exc:
            logger.error("Gmail sync failed: %s", exc)
            return self.get_inbox()

    def get_inbox(self) -> List[Dict[str, Any]]:
        """
        Returns all inbox items (Live Gmail if connected, or demo emails)
        with real-time Trust Firewall risk evaluations.
        """
        source_emails = self.live_emails_cache if self.is_connected else self.demo_emails
        processed_emails = []

        for mail_item in source_emails:
            content_to_eval = (
                f"Subject: {mail_item.get('subject')}\n"
                f"From: {mail_item.get('sender_name')} ({mail_item.get('sender')})\n"
                f"Body: {mail_item.get('body')}"
            )
            action_name = mail_item.get("proposed_action", "summarize_email")

            firewall_res = self.firewall.evaluate_proposed_action(
                action_name=action_name,
                content=content_to_eval
            )

            # System 1 Laya Reflex Evaluation (0 Gemini LLM tokens)
            laya_res = laya_service_instance.evaluate_intent_and_risk(content_to_eval)
            laya_signals = laya_res.get("signals", {})
            scam_prob = float(laya_signals.get("scam_probability", 0.05))

            processed_item = dict(mail_item)
            processed_item["firewall_evaluation"] = firewall_res
            processed_item["computed_decision"] = firewall_res.get("decision")
            processed_item["computed_risk"] = firewall_res.get("risk_level")
            processed_item["laya_evaluation"] = {
                "decision": laya_res.get("action", "AUTO_ACT"),
                "scam_probability": round(scam_prob, 3),
                "confidence": 0.98 if laya_res.get("risk_level") == "HIGH" else 0.95,
                "latency_ms": laya_res.get("latency_ms", 1.0),
                "tokens_consumed": 0,
            }
            processed_item["is_live"] = self.is_connected
            processed_emails.append(processed_item)

        return processed_emails

    def get_email_by_id(self, email_id: str) -> Dict[str, Any]:
        for item in self.get_inbox():
            if item.get("id") == email_id:
                return item
        return {}

    def execute_email_action(self, email_id: str, user_approved: bool = False) -> Dict[str, Any]:
        """
        Executes a proposed email action subject to Trust Firewall decision gate.
        """
        email_obj = self.get_email_by_id(email_id)
        if not email_obj:
            return {"status": "ERROR", "message": "Email not found"}

        eval_res = email_obj.get("firewall_evaluation", {})
        decision = eval_res.get("decision")
        action_name = email_obj.get("proposed_action", "process_email")

        if decision == "BLOCK":
            return {
                "status": "BLOCKED",
                "message": f"Action '{action_name}' is BLOCKED by Trust Firewall.",
                "reason": eval_res.get("decision_reason"),
                "why": eval_res.get("why"),
                "recommended_action": eval_res.get("recommended_action")
            }
        elif decision == "ASK_USER" and not user_approved:
            return {
                "status": "REQUIRES_APPROVAL",
                "message": f"Action '{action_name}' requires explicit user confirmation.",
                "reason": eval_res.get("decision_reason"),
                "recommended_action": eval_res.get("recommended_action")
            }
        else:
            return {
                "status": "SUCCESS",
                "message": f"Action '{action_name}' executed safely for email '{email_obj.get('subject')}'.",
                "action_type": action_name,
                "execution_mode": "AUTO_ACT" if decision == "ALLOW" else "USER_APPROVED"
            }

