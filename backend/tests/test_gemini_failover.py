"""
Unit tests for VeristasOS Gemini Dual-Key Intelligence & Automatic Failover Engine.
Runs with standard python3 -m unittest and pytest.
"""

import sys
from pathlib import Path
import unittest
from unittest.mock import MagicMock, patch

# Ensure backend directory is in sys.path
backend_path = Path(__file__).resolve().parents[1]
if str(backend_path) not in sys.path:
    sys.path.insert(0, str(backend_path))

from app.services.gemini_service import GeminiService
from app.services.ai_service import AIService
from app.services.ai_analyzer import analyze_with_ai


class TestGeminiFailover(unittest.TestCase):
    """Test suite for dual-key Gemini failover engine."""

    def test_gemini_configuration_states(self):
        """Test configuration detection for single key, dual key, and no key."""
        service = GeminiService()

        # No keys
        service.primary_key = ""
        service.secondary_key = ""
        self.assertFalse(service.is_configured())
        self.assertFalse(service.is_dual_key_enabled())
        status = service.get_status()
        self.assertEqual(status["active_key"], "none")

        # Single primary key
        service.primary_key = "AIzaSy_dummy_key_primary"
        service.secondary_key = ""
        self.assertTrue(service.is_configured())
        self.assertFalse(service.is_dual_key_enabled())
        status = service.get_status()
        self.assertTrue(status["primary_key_set"])
        self.assertFalse(status["secondary_key_set"])
        self.assertEqual(status["active_key"], "primary")

        # Dual keys
        service.secondary_key = "AIzaSy_dummy_key_secondary"
        self.assertTrue(service.is_configured())
        self.assertTrue(service.is_dual_key_enabled())
        status = service.get_status()
        self.assertTrue(status["dual_key_enabled"])
        self.assertEqual(status["active_key"], "primary")

    def test_gemini_primary_success(self):
        """Test that primary key is called and returns success directly."""
        service = GeminiService()
        service.primary_key = "AIzaSy_primary"
        service.secondary_key = "AIzaSy_secondary"
        service.reset_quota_state()

        with patch.object(service, "_call_gemini_endpoint") as mock_call:
            mock_call.return_value = (True, "Gemini generated response", 200, "")

            res = service.generate_content("Hello Gemini")

            self.assertTrue(res["success"])
            self.assertEqual(res["text"], "Gemini generated response")
            self.assertEqual(res["key_used"], "primary")
            self.assertFalse(res["failover_triggered"])
            self.assertEqual(mock_call.call_count, 1)
            self.assertEqual(mock_call.call_args[1]["key"], "AIzaSy_primary")

    def test_gemini_failover_on_quota_exhausted(self):
        """
        Test that when Primary key returns HTTP 429 / RESOURCE_EXHAUSTED,
        the service automatically catches the error and executes failover
        to the Secondary key seamlessly!
        """
        service = GeminiService()
        service.primary_key = "AIzaSy_primary_exhausted"
        service.secondary_key = "AIzaSy_secondary_active"
        service.reset_quota_state()

        def mock_endpoint_behavior(key, payload, timeout=15):
            if key == "AIzaSy_primary_exhausted":
                # Simulate 429 Too Many Requests / Quota Exceeded
                return (False, None, 429, "Resource has been exhausted (e.g. check quota).")
            if key == "AIzaSy_secondary_active":
                return (True, "Response served from secondary key after failover!", 200, "")
            return (False, None, 500, "Unknown key")

        with patch.object(service, "_call_gemini_endpoint", side_effect=mock_endpoint_behavior):
            res = service.generate_content("Tell me about cybersecurity")

            self.assertTrue(res["success"])
            self.assertIn("Response served from secondary key", res["text"])
            self.assertEqual(res["key_used"], "secondary")
            self.assertTrue(res["failover_triggered"])
            self.assertTrue(service.primary_exhausted)

            # Check diagnostic status now reflects failover active
            status = service.get_status()
            self.assertEqual(status["active_key"], "secondary")
            self.assertIn("Secondary Key", status["status_label"])

    def test_gemini_both_keys_exhausted_graceful_handling(self):
        """Test graceful handling when both keys are exhausted without crashing."""
        service = GeminiService()
        service.primary_key = "AIzaSy_key1"
        service.secondary_key = "AIzaSy_key2"
        service.reset_quota_state()

        with patch.object(service, "_call_gemini_endpoint") as mock_call:
            # Both keys return quota exhausted
            mock_call.return_value = (False, None, 429, "Quota limit exceeded")

            res = service.generate_content("Verify this bank link")

            self.assertFalse(res["success"])
            self.assertTrue(res["both_exhausted"])
            self.assertTrue(service.primary_exhausted)
            self.assertTrue(service.secondary_exhausted)

            # Calling reset restores key states
            service.reset_quota_state()
            self.assertFalse(service.primary_exhausted)
            self.assertFalse(service.secondary_exhausted)

    def test_ai_service_gemini_integration_with_fallback(self):
        """Test that AIService uses Gemini when configured, and falls back gracefully if exhausted."""
        ai_service = AIService()
        ai_service.gemini_service.primary_key = "AIzaSy_test_key"
        ai_service.gemini_service.secondary_key = ""
        ai_service.gemini_service.reset_quota_state()

        # 1. Successful Gemini call
        with patch.object(ai_service.gemini_service, "generate_content") as mock_gemini:
            mock_gemini.return_value = {
                "success": True,
                "text": "Gemini answer to prompt",
                "provider": "Google Gemini (gemini-1.5-flash)",
            }

            res = ai_service.generate_response("Explain quantum computing")
            self.assertTrue(res["success"])
            self.assertEqual(res["text"], "Gemini answer to prompt")

        # 2. When Gemini fails/exhausted, AIService falls back to local safety engine
        with patch.object(ai_service.gemini_service, "generate_content") as mock_gemini:
            mock_gemini.return_value = {"success": False, "error": "Quota exhausted"}

            res = ai_service.generate_response("quantum computing")
            self.assertTrue(res["success"])
            self.assertIn("Quantum Computing", res["text"])
            self.assertIn("Local Safety Engine", res["provider"])

    def test_ai_analyzer_uses_gemini_when_available(self):
        """Test that truth & claim misinformation analysis uses Gemini when configured."""
        gemini_dummy_response = """
VERDICT:
HIGH RISK

CONFIDENCE:
92

SUMMARY:
Sensationalist urgency detected with strong bank impersonation markers.

RISK FACTORS:
- Urgency pressure to click link
- Bank impersonation
- Suspicious external domain

VERIFICATION STEPS:
- Check official SBI portal directly
- Do not submit credentials on external link
""".strip()

        with patch("app.services.ai_analyzer.gemini_service_instance") as mock_instance:
            mock_instance.is_configured.return_value = True
            mock_instance.generate_content.return_value = {
                "success": True,
                "text": gemini_dummy_response,
                "provider": "Google Gemini (gemini-1.5-flash) [Primary Key]",
            }

            analysis = analyze_with_ai(
                "URGENT: Your SBI account will be blocked today! Click http://sbi-kyc.com",
                {"sensationalism_score": 85, "word_count": 12, "exclamation_count": 1, "uppercase_word_count": 2, "sensational_words": ["URGENT"]},
            )

            self.assertTrue(analysis["available"])
            self.assertEqual(analysis["verdict"], "HIGH RISK")
            self.assertEqual(analysis["confidence"], 92)
            self.assertGreaterEqual(len(analysis["risk_factors"]), 2)
            self.assertIn("Google Gemini", analysis["provider"])


if __name__ == "__main__":
    unittest.main()
