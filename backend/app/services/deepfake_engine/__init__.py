"""VeristasOS Deepfake Detection Engine (integrated from Project-007 / DeepShield)."""

from app.services.deepfake_engine.predictor import (
    analyze_deepfake_image,
    analyze_deepfake_video,
    build_demo_video_bytes,
    download_model_weights,
    get_deepfake_status,
    get_demo_sample_path,
)

__all__ = [
    "analyze_deepfake_image",
    "analyze_deepfake_video",
    "build_demo_video_bytes",
    "download_model_weights",
    "get_deepfake_status",
    "get_demo_sample_path",
]
