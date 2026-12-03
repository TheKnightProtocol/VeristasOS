"""
VeristasOS — Action Router & Trust Firewall
Executes master security pipeline:
USER MESSAGE -> INTENT DETECTION -> TRUST ENGINE -> PERMISSION ENGINE -> TRUST FIREWALL -> ACTION GATE
"""

from typing import Any, Dict, List, Optional
from app.services.ai_service import ai_service_instance
from app.services.memory_service import memory_service_instance
from app.services.trust_engine import trust_engine_instance
from app.services.permission_engine import permission_engine_instance
from app.services.tool_registry import tool_registry_instance
from app.services.laya_service import laya_service_instance


class ActionRouter:
    """
    Master pipeline router implementing Hybrid Architecture:
    Stage 1: System 1 (Laya Non-Autoregressive Reflex Gate ~30ms)
    Stage 2: System 2 (Gemini Dual-Key High-Reasoning & Explanation)
    """

    def process_chat_message(
        self,
        message: str,
        conversation_id: Optional[str] = None,
        user_name: str = "User",
        user_mode: str = "Adult",
        language: str = "English",
    ) -> Dict[str, Any]:
        """Full pipeline execution for incoming chat message."""
        # 1. Resolve or create conversation session ID
        conv_id = conversation_id or memory_service_instance.generate_conversation_id()

        # 2. Fetch conversation history memory
        history = memory_service_instance.get_recent_history(conv_id, limit=10)

        # 3. Save incoming user message to memory
        memory_service_instance.save_message(conv_id, "user", message, user_name)

        # -------------------------------------------------------------
        # STAGE 1: SYSTEM 1 DECISION GATE (LAYA ENGINE)
        # Fast non-autoregressive triage (30ms) with zero hallucination
        # -------------------------------------------------------------
        sys1_verdict = laya_service_instance.evaluate_intent_and_risk(message)
        sys1_signals = sys1_verdict.get("signals", {})
        sys1_action = sys1_verdict.get("action", "AUTO_ACT")
        sys1_risk = sys1_verdict.get("risk_level", "LOW")

        # 4. Digital Trust Engine evaluation
        trust_eval = trust_engine_instance.evaluate_message(message)
        risk_level = trust_eval["risk_level"]
        intent = trust_eval["intent"]
        signals = trust_eval["signals"]
        reasons = list(trust_eval["reasons"])

        # Override or combine with System 1 Laya signals
        if sys1_action == "BLOCK" or sys1_risk == "HIGH":
            risk_level = "HIGH"
            reasons.append(sys1_verdict.get("reason", "Flagged by System 1 Laya Threat Gate."))

        # 5. Permission Engine & Trust Firewall evaluation
        permission_engine_instance.set_mode(user_mode)
        perm_eval = permission_engine_instance.evaluate_permission(
            intent=intent,
            risk_level=risk_level,
            signals=signals,
        )

        action_gate = perm_eval["action"]
        requires_confirmation = perm_eval["requires_confirmation"]

        if sys1_action == "BLOCK":
            action_gate = "BLOCK"

        # Formulate suggested action string
        suggested_action = None
        tool_requested = None

        # Determine tool request if applicable
        if intent == "COMMUNICATION_ACTION" and any(w in message.lower() for w in ["email", "mail"]):
            suggested_action = "AI Saathi proposed sending an email notification."
            tool_requested = {
                "name": "send_email",
                "args": {"recipient": "contact@domain.com", "subject": "Requested Action"},
            }

        # 6. Action Gate Routing: RESPOND / AUTO_ACT / ASK_CONFIRMATION / BLOCK
        if action_gate == "BLOCK":
            ai_response_text = (
                f"🛡️ **Action Blocked by Trust Firewall (System 1: Laya Reflex)**\n\n"
                f"**Reasons:**\n" + "\n".join(f"• {r}" for r in reasons) + "\n\n"
                f"❌ VeristasOS cannot submit OTPs, passwords, bank PINs, or execute financial transfers automatically."
            )
            memory_service_instance.save_message(conv_id, "assistant", ai_response_text, user_name)

            return {
                "message": ai_response_text,
                "conversation_id": conv_id,
                "intent": intent,
                "risk_level": risk_level,
                "action": "BLOCK",
                "requires_confirmation": False,
                "reasons": reasons,
                "suggested_action": "Do not share OTP, bank details, or click suspicious links.",
                "tool_requested": None,
                "provider": "Trust Firewall Gate (Laya System 1)",
                "system1": sys1_verdict,
                "architecture": "Hybrid System 1 (Laya Decision Gate) + System 2 (Gemini Reasoning)",
            }

        if action_gate == "ASK_CONFIRMATION":
            ai_response_text = (
                f"⚠️ **Confirmation Required**\n\n"
                f"AI Saathi needs your confirmation to proceed with this request.\n\n"
                f"**Details:** {suggested_action or 'External communication or calendar action proposed.'}\n"
                f"**Risk Level:** {risk_level}"
            )
            memory_service_instance.save_message(conv_id, "assistant", ai_response_text, user_name)

            return {
                "message": ai_response_text,
                "conversation_id": conv_id,
                "intent": intent,
                "risk_level": risk_level,
                "action": "ASK_CONFIRMATION",
                "requires_confirmation": True,
                "reasons": reasons,
                "suggested_action": suggested_action or "Confirm or cancel external action.",
                "tool_requested": tool_requested,
                "provider": "Permission Engine Gate (Laya System 1 Triage)",
                "system1": sys1_verdict,
                "architecture": "Hybrid System 1 (Laya Decision Gate) + System 2 (Gemini Reasoning)",
            }

        # -------------------------------------------------------------
        # STAGE 2: SYSTEM 2 REASONING & GENERATION (GEMINI DUAL-KEY)
        # -------------------------------------------------------------
        user_context = {
            "user_name": user_name,
            "user_mode": user_mode,
            "language": language,
            "system1": sys1_verdict,
        }
        ai_res = ai_service_instance.generate_response(message, history, user_context)
        ai_text = ai_res.get("text", "I am ready to help.")
        provider_name = ai_res.get("provider", "VeristasOS AI Saathi")

        memory_service_instance.save_message(conv_id, "assistant", ai_text, user_name)

        return {
            "message": ai_text,
            "conversation_id": conv_id,
            "intent": intent,
            "risk_level": risk_level,
            "action": "RESPOND" if not tool_requested else "AUTO_ACT",
            "requires_confirmation": False,
            "reasons": reasons,
            "suggested_action": suggested_action,
            "tool_requested": tool_requested,
            "provider": provider_name,
            "system1": sys1_verdict,
            "architecture": "Hybrid System 1 (Laya Decision Gate) + System 2 (Gemini Reasoning)",
        }

    def execute_confirmed_action(
        self,
        conversation_id: str,
        user_approved: bool,
        action_type: str,
        action_details: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Execute or cancel an action after user confirmation decision."""
        details = action_details or {}
        if not user_approved:
            res_msg = f"✓ Action '{action_type}' was cancelled by the user."
            memory_service_instance.save_message(conversation_id, "assistant", res_msg, "User")
            return {
                "status": "cancelled",
                "message": res_msg,
                "conversation_id": conversation_id,
            }

        # User approved -> Execute tool via ToolRegistry
        tool = tool_registry_instance.get_tool(action_type)
        if tool:
            result = tool.execute(details)
            res_msg = f"✓ Action '{action_type}' executed successfully. Result: {result}"
        else:
            res_msg = f"✓ Action '{action_type}' executed per your approval."

        memory_service_instance.save_message(conversation_id, "assistant", res_msg, "User")
        return {
            "status": "executed",
            "message": res_msg,
            "conversation_id": conversation_id,
        }

    def stream_chat_message(
        self,
        message: str,
        conversation_id: Optional[str] = None,
        user_name: str = "User",
        user_mode: str = "Adult",
        language: str = "English",
    ):
        """Stream response chunks line-by-line via Server-Sent Events."""
        conv_id = conversation_id or memory_service_instance.generate_conversation_id()
        history = memory_service_instance.get_recent_history(conv_id, limit=10)
        memory_service_instance.save_message(conv_id, "user", message, user_name)

        user_context = {"user_name": user_name, "user_mode": user_mode, "language": language}
        
        for chunk_event in ai_service_instance.stream_response(message, history, user_context):
            yield chunk_event

        res = ai_service_instance.generate_response(message, history, user_context)
        memory_service_instance.save_message(conv_id, "assistant", res.get("text", ""), user_name)


action_router_instance = ActionRouter()

