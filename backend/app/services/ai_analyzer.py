"""
VeristasOS Local AI Analysis Service

Integrates LocalAIRouter to interpret text signals using the local Qwen2.5 3B model.
Gracefully handles server offline states and timeouts without crashing the application.
"""

from __future__ import annotations

import re
from typing import Any
from app.ai.router import LocalAIRouter
from app.services.gemini_service import gemini_service_instance


router = LocalAIRouter()


def analyze_with_ai(
    text: str,
    text_analysis: dict[str, Any],
) -> dict[str, Any]:
    """
    AI interpretation layer for VeristasOS with Google Gemini dual-key failover
    and local llama.cpp / deterministic fallback.
    """
    prompt = f"""
You are the VeristasOS Truth Intelligence Engine.

Analyze linguistic misinformation risk for the text below.

RULES:
1. Do NOT claim that the content is definitively true or false.
2. Focus on sensationalism, emotional manipulation, repetition, exaggerated claims, and unsupported certainty.
3. Be concise and practical.

CONTENT:
{text[:4000]}

DETERMINISTIC LINGUISTIC SIGNALS:
- Sensationalism score: {text_analysis.get('sensationalism_score')}
- Word count: {text_analysis.get('word_count')}
- Exclamation count: {text_analysis.get('exclamation_count')}
- Uppercase word count: {text_analysis.get('uppercase_word_count')}
- Sensational words: {text_analysis.get('sensational_words')}

Return exactly:

VERDICT:
LOW RISK (or MODERATE RISK or HIGH RISK)

CONFIDENCE:
85

SUMMARY:
<concise overall interpretation>

RISK FACTORS:
- <factor 1>
- <factor 2>
- <factor 3>

VERIFICATION STEPS:
- <step 1>
- <step 2>
""".strip()

    try:
        content = ""
        provider_name = ""

        # 1. Primary Intelligence: Google Gemini with Dual-Key Automatic Failover
        if gemini_service_instance.is_configured():
            gemini_res = gemini_service_instance.generate_content(
                prompt=prompt,
                system_prompt="You are the VeristasOS Truth Intelligence Engine. Follow all requested formatting rules.",
                temperature=0.2,
                max_tokens=1200,
            )
            if gemini_res.get("success"):
                content = gemini_res.get("text", "").strip()
                provider_name = gemini_res.get("provider", "Google Gemini")

        # 2. Local llama.cpp router fallback
        if not content and router.is_available():
            result = router.generate(prompt, max_tokens=220, temperature=0.2)
            if result.success:
                content = result.content.strip()
                provider_name = "Local Qwen llama.cpp"

        # 3. If neither model returned content, return deterministic fallback
        if not content:
            return {
                "available": False,
                "message": "AI analysis temporarily unavailable",
                "verdict": "UNAVAILABLE",
                "confidence": 0,
                "summary": "AI engine is offline or unconfigured. Deterministic linguistic analysis is active.",
                "risk_factors": [],
                "verification_steps": [
                    "Verify the publisher and author identity.",
                    "Check independent news sources for confirmation.",
                ],
                "error": "No reachable AI provider (Gemini or Local)",
            }

        verdict = extract_verdict(content)
        confidence = extract_confidence(content)
        summary = extract_section(content, "SUMMARY:", "Linguistic analysis complete.")
        if summary == "Linguistic analysis complete." and "WHY:" in content:
            summary = extract_section(content, "WHY:", "Linguistic analysis complete.")

        risk_factors = extract_list_section(content, "RISK FACTORS:")
        if not risk_factors and "SIGNALS:" in content:
            risk_factors = extract_list_section(content, "SIGNALS:")

        verification_steps = extract_list_section(content, "VERIFICATION STEPS:")
        if not verification_steps and "ACTION:" in content:
            action_text = extract_section(content, "ACTION:", "")
            if action_text:
                verification_steps = [action_text]

        if not verification_steps:
            verification_steps = [
                "Locate original source reporting.",
                "Verify publication date and background context.",
            ]

        return {
            "available": True,
            "message": f"AI truth analysis complete ({provider_name})",
            "provider": provider_name,
            "verdict": verdict,
            "confidence": confidence,
            "summary": summary,
            "risk_factors": risk_factors[:5],
            "verification_steps": verification_steps[:5],
            "raw": content,
        }

    except Exception as exc:
        return {
            "available": False,
            "message": "Local AI analysis temporarily unavailable",
            "verdict": "UNAVAILABLE",
            "confidence": 0,
            "summary": "The local AI engine encountered an error.",
            "risk_factors": [],
            "verification_steps": ["Verify claims independently using primary sources."],
            "error": str(exc),
        }


def extract_verdict(content: str) -> str:
    match = re.search(
        r"VERDICT:\s*(LOW RISK|MODERATE RISK|HIGH RISK|VERY HIGH RISK)",
        content,
        re.IGNORECASE,
    )
    if not match:
        return "MODERATE RISK"
    return match.group(1).upper()


def extract_confidence(content: str) -> int:
    match = re.search(
        r"CONFIDENCE:\s*(\d{1,3})",
        content,
        re.IGNORECASE,
    )
    if not match:
        return 75
    return min(100, int(match.group(1)))


def extract_section(content: str, heading: str, default: str) -> str:
    if heading not in content:
        return default
    value = content.split(heading, 1)[1]
    headings = ["VERDICT:", "CONFIDENCE:", "SUMMARY:", "WHY:", "RISK FACTORS:", "SIGNALS:", "VERIFICATION STEPS:", "ACTION:"]
    for h in headings:
        if h != heading and h in value:
            value = value.split(h, 1)[0]
    return value.strip() or default


def extract_list_section(content: str, heading: str) -> list[str]:
    if heading not in content:
        return []
    value = content.split(heading, 1)[1]
    headings = ["VERDICT:", "CONFIDENCE:", "SUMMARY:", "WHY:", "RISK FACTORS:", "SIGNALS:", "VERIFICATION STEPS:", "ACTION:"]
    for h in headings:
        if h != heading and h in value:
            value = value.split(h, 1)[0]

    lines = value.splitlines()
    items = []
    for line in lines:
        line = line.strip()
        if not line:
            continue
        line = re.sub(r"^[\-\*\•\d\.\)\s]+", "", line).strip()
        if line:
            items.append(line)
    return items