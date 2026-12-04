"""Tests for the Project-007 (DeepShield) integration inside VeristasOS."""

import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from fastapi.testclient import TestClient
from app.main import app
from app.services.deepfake_engine import (
    analyze_deepfake_image,
    analyze_deepfake_video,
    build_demo_video_bytes,
    get_deepfake_status,
    get_demo_sample_path,
)

client = TestClient(app)


def test_deepfake_status_endpoint():
    res = client.get("/api/deepfake/status")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "success"
    assert "torch_available" in data
    assert "opencv_available" in data
    assert data["demo_samples_available"] is True


def test_deepfake_demo_real_and_fake_endpoints():
    for sample_type in ("real", "fake"):
        res = client.post(f"/api/deepfake/demo/{sample_type}?gradcam=true&alpha=0.5")
        assert res.status_code == 200
        data = res.json()
        assert data["status"] == "success"
        assert data["demo_sample"] == sample_type
        assert data["label"] in ("Real", "Fake")
        assert data["display_label"] in ("Real", "Fake", "Uncertain")
        assert 0.0 <= data["prob_real"] <= 1.0
        assert 0.0 <= data["prob_fake"] <= 1.0
        assert data["fft_spectrum_b64"].startswith("data:image/png;base64,")
        if data["model_loaded"]:
            assert data["gradcam_overlay_b64"].startswith("data:image/png;base64,")
            assert data["gradcam_heatmap_b64"].startswith("data:image/png;base64,")


def test_deepfake_analyze_image_upload_endpoint():
    real_path = get_demo_sample_path("real")
    assert real_path is not None
    with open(real_path, "rb") as f:
        res = client.post(
            "/api/deepfake/analyze-image?gradcam=true&alpha=0.6&crop_face=false",
            files={"file": ("real_demo.png", f.read(), "image/png")},
        )
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "success"
    assert data["media_type"] == "image"
    assert "trust_firewall" in data
    assert data["trust_firewall"]["decision"] in ("ALLOW", "ASK_CONFIRMATION", "BLOCK")


def test_deepfake_analyze_image_rejects_bad_extension():
    res = client.post(
        "/api/deepfake/analyze-image",
        files={"file": ("payload.exe", b"not-an-image", "application/octet-stream")},
    )
    assert res.status_code == 415


def test_deepfake_demo_video_and_upload_endpoints():
    status = get_deepfake_status()
    if not status["video_supported"]:
        return

    res_demo = client.post("/api/deepfake/demo-video?num_frames=4&gradcam=true")
    assert res_demo.status_code == 200
    demo_data = res_demo.json()
    assert demo_data["status"] == "success"
    assert demo_data["frames_analyzed"] == 4
    assert len(demo_data["frame_results"]) == 4
    assert len(demo_data["suspicious_frames"]) >= 1

    video_bytes = build_demo_video_bytes()
    res_up = client.post(
        "/api/deepfake/analyze-video?num_frames=4&gradcam=false",
        files={"file": ("clip.avi", video_bytes, "video/x-msvideo")},
    )
    assert res_up.status_code == 200
    up_data = res_up.json()
    assert up_data["status"] == "success"
    assert up_data["frames_analyzed"] == 4


def test_deepfake_service_fallback_when_no_weights(monkeypatch):
    monkeypatch.setenv("DEEPFAKE_MODEL_PATH", "nonexistent_missing_weights.pth")
    import app.services.deepfake_engine.predictor as pred

    monkeypatch.setattr(pred, "_CACHED_MODEL", None)
    monkeypatch.setattr(pred, "_find_weights_path", lambda: None)

    real_path = get_demo_sample_path("real")
    assert real_path is not None
    res = analyze_deepfake_image(real_path.read_bytes(), "real_demo.png", gradcam=True)
    assert res["engine_mode"] == "forensic-fft-fallback"
    assert res["model_loaded"] is False
    assert 0.0 <= res["prob_real"] <= 1.0
    assert res["fft_spectrum_b64"].startswith("data:image/png;base64,")
