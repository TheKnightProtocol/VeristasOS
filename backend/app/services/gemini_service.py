"""
VeristasOS — Google Gemini Dual-Key Intelligence Service
Provides high-availability intelligence layer with automatic failover between
two Gemini API keys (Primary and Secondary) when credits or quota are exhausted.
"""

from __future__ import annotations

import json
import logging
import os
import urllib.error
import urllib.request
from typing import Any, Dict, Generator, List, Optional, Tuple

from app.services.env_loader import load_project_env

logger = logging.getLogger("veristasos.gemini")


class GeminiService:
    """
    High-availability Gemini client supporting dual-key failover.
    Automatically catches quota exceeded (HTTP 429 / RESOURCE_EXHAUSTED)
    and switches seamlessly from Primary to Secondary API key.
    """

    def __init__(self) -> None:
        load_project_env()
        self.reload_keys()

    def reload_keys(self) -> None:
        """Reload keys and configuration from environment."""
        load_project_env()
        self.primary_key = (
            os.getenv("GEMINI_API_KEY_PRIMARY")
            or os.getenv("GEMINI_API_KEY_1")
            or os.getenv("GEMINI_API_KEY")
            or ""
        ).strip()

        self.secondary_key = (
            os.getenv("GEMINI_API_KEY_SECONDARY")
            or os.getenv("GEMINI_API_KEY_2")
            or ""
        ).strip()

        self.model = os.getenv("GEMINI_MODEL", "gemini-3-flash-preview").strip()
        self.base_url = "https://generativelanguage.googleapis.com/v1beta/models"

        # State tracking
        self.primary_exhausted: bool = False
        self.secondary_exhausted: bool = False
        self.last_failover_reason: str = ""
        self.total_requests: int = 0
        self.failover_count: int = 0

    def is_configured(self) -> bool:
        """Check if at least one Gemini key is provided."""
        return bool(self.primary_key or self.secondary_key)

    def is_dual_key_enabled(self) -> bool:
        """Check if both primary and secondary keys are configured."""
        return bool(self.primary_key and self.secondary_key)

    def get_status(self) -> Dict[str, Any]:
        """Return diagnostic status of the dual-key Gemini intelligence engine."""
        configured = self.is_configured()
        dual_enabled = self.is_dual_key_enabled()

        if not configured:
            label = "○ Gemini not configured (Add keys in .env)"
            active = "none"
        elif self.primary_exhausted and self.secondary_key and not self.secondary_exhausted:
            label = f"● Gemini Active on Secondary Key (Failover Active, Model: {self.model})"
            active = "secondary"
        elif self.primary_exhausted and self.secondary_exhausted:
            label = "⚠️ All Gemini API keys exhausted"
            active = "exhausted"
        elif dual_enabled:
            label = f"● Gemini Active (Primary Key, Failover Ready, Model: {self.model})"
            active = "primary"
        else:
            label = f"● Gemini Active (Single Key, Model: {self.model})"
            active = "primary" if self.primary_key else "secondary"

        return {
            "configured": configured,
            "primary_key_set": bool(self.primary_key),
            "secondary_key_set": bool(self.secondary_key),
            "dual_key_enabled": dual_enabled,
            "active_key": active,
            "primary_exhausted": self.primary_exhausted,
            "secondary_exhausted": self.secondary_exhausted,
            "last_failover_reason": self.last_failover_reason,
            "model": self.model,
            "total_requests": self.total_requests,
            "failover_count": self.failover_count,
            "status_label": label,
        }

    def reset_quota_state(self) -> None:
        """Reset exhausted key states (e.g. after daily quota renewal)."""
        self.primary_exhausted = False
        self.secondary_exhausted = False
        self.last_failover_reason = ""

    def _build_payload(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        history: Optional[List[Dict[str, str]]] = None,
        temperature: float = 0.3,
        max_tokens: int = 1000,
    ) -> Dict[str, Any]:
        """Format Gemini API request payload."""
        contents: List[Dict[str, Any]] = []

        if history:
            for turn in history[-8:]:
                role = turn.get("role", "user")
                # Gemini expects 'user' or 'model'
                gemini_role = "model" if role in ("assistant", "system", "model") else "user"
                msg_text = turn.get("message") or turn.get("content") or ""
                if msg_text:
                    contents.append({
                        "role": gemini_role,
                        "parts": [{"text": msg_text}]
                    })

        contents.append({
            "role": "user",
            "parts": [{"text": prompt}]
        })

        payload: Dict[str, Any] = {
            "contents": contents,
            "generationConfig": {
                "temperature": temperature,
                "maxOutputTokens": max_tokens,
            }
        }

        if system_prompt:
            payload["systemInstruction"] = {
                "parts": [{"text": system_prompt}]
            }

        return payload

    def _is_quota_or_exhausted_error(self, status_code: int, error_body: str) -> bool:
        """Detect whether error is due to credit exhaustion, rate limit, high demand, or invalid key."""
        if status_code in (429, 403, 402, 503, 502, 504):
            return True
        error_lower = error_body.lower()
        signals = [
            "resource_exhausted",
            "quota",
            "rate limit",
            "too many requests",
            "credit",
            "insufficient",
            "exceeded",
            "api_key_invalid",
            "permission_denied",
            "high demand",
            "spikes in demand",
            "temporarily unavailable",
        ]
        return any(s in error_lower for s in signals)

    def _call_gemini_endpoint(
        self,
        key: str,
        payload: Dict[str, Any],
        timeout: int = 15,
    ) -> Tuple[bool, Optional[str], Optional[int], str]:
        """
        Execute raw HTTP POST to Gemini generateContent with auto model fallback.
        Returns (success, generated_text, http_status, error_message).
        """
        candidate_models = [self.model]
        for m in ("gemini-3-flash-preview", "gemini-3.5-flash", "gemini-flash-latest"):
            if m not in candidate_models:
                candidate_models.append(m)

        last_code = None
        last_err = ""

        for model_candidate in candidate_models:
            url = f"{self.base_url}/{model_candidate}:generateContent?key={key}"
            data = json.dumps(payload).encode("utf-8")
            headers = {"Content-Type": "application/json"}

            req = urllib.request.Request(url, data=data, headers=headers, method="POST")

            try:
                with urllib.request.urlopen(req, timeout=timeout) as response:
                    status = response.status
                    body = response.read().decode("utf-8")
                    if status == 200:
                        parsed = json.loads(body)
                        candidates = parsed.get("candidates", [])
                        if candidates:
                            parts = candidates[0].get("content", {}).get("parts", [])
                            if parts:
                                text = parts[0].get("text", "").strip()
                                # Adopt working model
                                self.model = model_candidate
                                return True, text, status, ""
                        return True, "", status, "Empty candidate content returned"
                    last_code = status
                    last_err = f"Unexpected HTTP status {status}: {body}"

            except urllib.error.HTTPError as http_err:
                try:
                    err_body = http_err.read().decode("utf-8")
                except Exception:
                    err_body = str(http_err)
                last_code = http_err.code
                last_err = err_body
                # If model not found (404), try next candidate model
                if http_err.code == 404:
                    continue
                # For 429/503/quota, break out so failover to secondary key can occur
                break

            except Exception as exc:
                last_code = None
                last_err = str(exc)
                break

        return False, None, last_code, last_err

    def generate_content(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        history: Optional[List[Dict[str, str]]] = None,
        temperature: float = 0.3,
        max_tokens: int = 1000,
        timeout: int = 15,
    ) -> Dict[str, Any]:
        """
        Primary execution method with automatic failover from Primary to Secondary key.
        """
        if not self.is_configured():
            return {
                "success": False,
                "error": "No Gemini API keys configured in .env",
                "provider": "Gemini Engine (Unconfigured)",
            }

        self.total_requests += 1
        payload = self._build_payload(
            prompt=prompt,
            system_prompt=system_prompt,
            history=history,
            temperature=temperature,
            max_tokens=max_tokens,
        )

        # 1. Attempt Primary Key if available and not marked exhausted
        if self.primary_key and not self.primary_exhausted:
            success, text, code, err = self._call_gemini_endpoint(
                key=self.primary_key,
                payload=payload,
                timeout=timeout,
            )

            if success and text is not None:
                return {
                    "success": True,
                    "text": text,
                    "provider": f"Google Gemini ({self.model}) [Primary Key]",
                    "key_used": "primary",
                    "failover_triggered": False,
                }

            # Check if failure warrants failover
            is_quota = self._is_quota_or_exhausted_error(code or 500, err)
            if is_quota:
                self.primary_exhausted = True
                self.last_failover_reason = f"Primary key exhausted (Code {code}): {err[:120]}"
                logger.warning(
                    "[VeristasOS Gemini Failover] Primary API key credits/quota exhausted (%s). "
                    "Switching automatically to Secondary Gemini API key...",
                    code,
                )

        # 2. Attempt Secondary Key (Failover) if configured
        if self.secondary_key and not self.secondary_exhausted:
            self.failover_count += 1
            success, text, code, err = self._call_gemini_endpoint(
                key=self.secondary_key,
                payload=payload,
                timeout=timeout,
            )

            if success and text is not None:
                return {
                    "success": True,
                    "text": text,
                    "provider": f"Google Gemini ({self.model}) [Secondary Key - Failover]",
                    "key_used": "secondary",
                    "failover_triggered": True,
                    "failover_note": "Primary key quota was exhausted; request served by Secondary key.",
                }

            # Secondary also failed
            if self._is_quota_or_exhausted_error(code or 500, err):
                self.secondary_exhausted = True
                self.last_failover_reason = f"Both keys exhausted. Secondary error (Code {code}): {err[:120]}"
                logger.error("[VeristasOS Gemini Failover] Secondary API key also exhausted (%s).", code)

            return {
                "success": False,
                "error": f"Secondary key failed: {err}",
                "provider": "Gemini Engine (Secondary Failed)",
                "both_exhausted": True,
            }

        # If we got here, either no valid key succeeded or all keys exhausted
        return {
            "success": False,
            "error": self.last_failover_reason or "All configured Gemini keys failed or are exhausted.",
            "provider": "Gemini Engine (All Keys Exhausted)",
            "primary_exhausted": self.primary_exhausted,
            "secondary_exhausted": self.secondary_exhausted,
        }

    def stream_content(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        history: Optional[List[Dict[str, str]]] = None,
        temperature: float = 0.3,
        max_tokens: int = 1000,
    ) -> Generator[Dict[str, Any], None, None]:
        """
        Generate streaming chunks with dual-key resilience.
        Streams SSE-compatible dictionaries.
        """
        res = self.generate_content(
            prompt=prompt,
            system_prompt=system_prompt,
            history=history,
            temperature=temperature,
            max_tokens=max_tokens,
        )

        if not res.get("success"):
            yield {
                "chunk": "",
                "error": res.get("error", "Gemini stream unavailable"),
                "provider": res.get("provider", "Gemini Engine"),
            }
            return

        text = res.get("text", "")
        provider = res.get("provider", "Google Gemini")
        failover = res.get("failover_triggered", False)

        # Stream lines progressively
        for line in text.split("\n"):
            yield {
                "chunk": line + "\n",
                "provider": provider,
                "failover": failover,
            }


# Singleton instance
gemini_service_instance = GeminiService()
