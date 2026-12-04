"""
VeristasOS Deepfake & Media Manipulation Detector Service

Integrates the Project-007 (DeepShield) EfficientNet-B0 + Grad-CAM + 2D FFT
deepfake detection engine alongside lightweight CPU forensic heuristics.

Preserves backward compatibility with DEEPFAKE_ENABLED for /api/analyze-image
while powering the dedicated /api/deepfake/* endpoints.
"""

from __future__ import annotations

import io
import os
from typing import Any
from PIL import Image, ImageStat

from app.services.deepfake_engine import (
    analyze_deepfake_image,
    get_deepfake_status,
)


class DeepfakeDetector:
    """
    Modular media manipulation and deepfake risk analyzer.
    Combines DeepShield EfficientNet-B0 neural scoring (when weights are present)
    with CPU forensic heuristics (texture variance, resolution, EXIF tags).
    """

    def __init__(self, default_model: str = "DeepShield EfficientNet-B0 + Forensics"):
        self.default_model = default_model

    def is_enabled(self) -> bool:
        """Return True if deepfake detection is enabled via DEEPFAKE_ENABLED env var."""
        env_val = os.getenv("DEEPFAKE_ENABLED", "false").lower()
        return env_val in ("true", "1", "yes", "on")

    def get_status(self) -> dict[str, Any]:
        """Return combined status of the DeepfakeDetector and DeepShield neural engine."""
        status = get_deepfake_status()
        status["enabled_by_env"] = self.is_enabled()
        status["default_model"] = self.default_model
        return status

    def analyze_media(
        self,
        file_bytes: bytes,
        filename: str,
        content_type: str | None = None,
        exif_data: dict[str, Any] | None = None,
        force_enable: bool = False,
        gradcam: bool = False,
    ) -> dict[str, Any]:
        """
        Analyze image bytes for manipulation and synthetic media indicators.
        """
        enabled = force_enable or self.is_enabled()

        if not enabled:
            return {
                "available": False,
                "media_type": "image",
                "deepfake_risk": 0,
                "manipulation_risk": 0,
                "confidence": 0,
                "signals": [],
                "explanation": "Deepfake analysis module is disabled in current /api/analyze-image config (use /api/deepfake/analyze-image or set DEEPFAKE_ENABLED=true).",
                "model": self.default_model,
            }

        if not file_bytes:
            return {
                "available": True,
                "media_type": "image",
                "deepfake_risk": 0,
                "manipulation_risk": 0,
                "confidence": 0,
                "signals": [],
                "explanation": "Empty image payload submitted.",
                "model": self.default_model,
            }

        signals: list[dict[str, Any]] = []
        manipulation_score = 15
        deepfake_score = 10

        # 1. Forensic pixel texture & resolution checks
        try:
            img = Image.open(io.BytesIO(file_bytes))
            grayscale = img.convert("L") if img.mode != "L" else img
            stat = ImageStat.Stat(grayscale)
            stddev = stat.stddev[0] if stat.stddev else 0.0

            if stddev < 5.0:
                manipulation_score += 30
                deepfake_score += 25
                signals.append({
                    "signal": "Texture Uniformity",
                    "score": 80,
                    "detail": f"Unusually smooth variance ({stddev:.2f}) detected, typical of synthetic image generation or heavy smoothing filters.",
                })
            else:
                signals.append({
                    "signal": "Texture Variance",
                    "score": 15,
                    "detail": f"Natural noise and texture variation detected (variance {stddev:.2f}).",
                })

            w, h = img.size
            if w < 120 or h < 120:
                manipulation_score += 15
                signals.append({
                    "signal": "Resolution Artifacts",
                    "score": 60,
                    "detail": "Low resolution image limits sub-pixel forgery detection accuracy.",
                })
        except Exception as exc:
            signals.append({
                "signal": "Stream Integrity",
                "score": 50,
                "detail": f"Forensic stream inspection note: {exc}",
            })

        # 2. EXIF Software Header Tags
        if exif_data:
            software = str(exif_data.get("Software", "")).lower()
            if any(tool in software for tool in ["photoshop", "gimp", "canva", "adobe", "midjourney", "stable"]):
                manipulation_score += 35
                signals.append({
                    "signal": "Editing Software Trace",
                    "score": 85,
                    "detail": f"EXIF metadata indicates software trace: '{exif_data.get('Software')}'.",
                })
            else:
                signals.append({
                    "signal": "EXIF Camera Headers",
                    "score": 10,
                    "detail": f"Standard metadata tags present ({len(exif_data)} tags).",
                })

        # 3. DeepShield EfficientNet-B0 neural analysis (when valid image & weights available)
        neural_result = None
        try:
            neural_result = analyze_deepfake_image(
                file_bytes=file_bytes,
                filename=filename,
                gradcam=gradcam,
            )
            deepfake_score = max(deepfake_score, int(neural_result.get("deepfake_risk", deepfake_score)))
            signals.extend(neural_result.get("signals", []))
        except Exception as exc:
            signals.append({
                "signal": "Neural Inference Note",
                "score": 0,
                "detail": f"Fallback heuristics used: {exc}",
            })

        deepfake_risk = max(0, min(100, deepfake_score))
        manipulation_risk = max(0, min(100, manipulation_score))
        confidence = (
            int(round(neural_result["confidence"] * 100))
            if neural_result and neural_result.get("model_loaded")
            else min(85, 40 + len(signals) * 10)
        )

        out = {
            "available": True,
            "media_type": "image",
            "deepfake_risk": deepfake_risk,
            "manipulation_risk": manipulation_risk,
            "confidence": confidence,
            "signals": signals,
            "explanation": (
                neural_result["explanation"]
                if neural_result
                else "This is an AI-assisted forensic risk estimate, not definitive proof of synthetic media."
            ),
            "model": neural_result["model"] if neural_result else self.default_model,
        }
        if neural_result:
            out.update({
                "label": neural_result["label"],
                "display_label": neural_result["display_label"],
                "prob_real": neural_result["prob_real"],
                "prob_fake": neural_result["prob_fake"],
                "clarity": neural_result["clarity"],
                "face_count": neural_result["face_count"],
                "engine_mode": neural_result["engine_mode"],
            })
        return out


deepfake_detector = DeepfakeDetector()
