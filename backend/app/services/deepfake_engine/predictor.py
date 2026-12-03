"""
Unified DeepShield Deepfake Inference Engine for VeristasOS.
Supports EfficientNet-B0 (+ optional FFT FrequencyBranch), Grad-CAM heatmaps,
Haar-cascade face detection, multi-frame video analysis, and offline demo samples.
"""

from __future__ import annotations

import base64
import io
import logging
import os
import tempfile
import threading
import time
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from PIL import Image, ImageStat

from app.services.deepfake_engine.face_detector import (
    CV2_AVAILABLE,
    count_faces,
    detect_and_crop_face,
)
from app.services.deepfake_engine.frequency_branch import compute_fft_analysis
from app.services.deepfake_engine.gradcam import (
    generate_gradcam,
    heatmap_to_colormap,
    overlay_heatmap,
)

if CV2_AVAILABLE:
    import cv2

try:
    import torch
    from torchvision import transforms
    TORCH_AVAILABLE = True
except Exception:
    torch = None  # type: ignore
    transforms = None  # type: ignore
    TORCH_AVAILABLE = False

logger = logging.getLogger("veristasos.deepfake")

IMAGE_SIZE = 224
NORMALIZE_MEAN = [0.485, 0.456, 0.406]
NORMALIZE_STD = [0.229, 0.224, 0.225]

MODEL_RELEASE_URL = (
    "https://github.com/priyankagnana/DeepShield/releases/download/model/best_model.pth"
)

PROJECT_ROOT = Path(__file__).resolve().parents[4]
BACKEND_ASSETS_SAMPLES = Path(__file__).resolve().parents[2] / "assets" / "deepfake_samples"

MODEL_CANDIDATES = [
    PROJECT_ROOT / "models" / "deepfake_best_model.pth",
    PROJECT_ROOT / "saved_models" / "best_model.pth",
    PROJECT_ROOT / "backend" / "models" / "deepfake_best_model.pth",
]

_MODEL_LOCK = threading.Lock()
_CACHED_MODEL = None
_CACHED_DEVICE = None
_CACHED_PATH: Optional[Path] = None
_CACHED_USE_FREQ: bool = False


def _get_device():
    if not TORCH_AVAILABLE:
        return None
    if torch.cuda.is_available():
        return torch.device("cuda")
    if hasattr(torch.backends, "mps") and torch.backends.mps.is_available():
        return torch.device("mps")
    return torch.device("cpu")


def _find_weights_path() -> Optional[Path]:
    env_path = os.getenv("DEEPFAKE_MODEL_PATH", "").strip()
    if env_path:
        p = Path(env_path)
        if p.is_file():
            return p
    for cand in MODEL_CANDIDATES:
        if cand.is_file():
            return cand
    return None


def download_model_weights(force: bool = False) -> Dict[str, Any]:
    """Download best_model.pth from the DeepShield GitHub release into models/deepfake_best_model.pth."""
    target = MODEL_CANDIDATES[0]
    if target.is_file() and not force:
        return {
            "downloaded": True,
            "already_present": True,
            "path": str(target),
            "size_bytes": target.stat().st_size,
        }

    target.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = target.with_suffix(".pth.tmp")
    try:
        urllib.request.urlretrieve(MODEL_RELEASE_URL, str(tmp_path))
        if not tmp_path.is_file() or tmp_path.stat().st_size < 1_000_000:
            raise RuntimeError("Downloaded weights file appears incomplete.")
        tmp_path.replace(target)
        # Invalidate cached model so next call loads newly downloaded weights
        with _MODEL_LOCK:
            global _CACHED_MODEL, _CACHED_PATH
            _CACHED_MODEL = None
            _CACHED_PATH = None
        return {
            "downloaded": True,
            "already_present": False,
            "path": str(target),
            "size_bytes": target.stat().st_size,
        }
    except Exception as exc:
        if tmp_path.exists():
            tmp_path.unlink(missing_ok=True)
        return {
            "downloaded": False,
            "already_present": False,
            "error": str(exc),
        }


def get_deepfake_model(auto_download: bool = False):
    """Load and cache the EfficientNet-B0 DeepfakeCNN model if PyTorch and weights are available."""
    global _CACHED_MODEL, _CACHED_DEVICE, _CACHED_PATH, _CACHED_USE_FREQ

    if not TORCH_AVAILABLE:
        return None, None

    with _MODEL_LOCK:
        if _CACHED_MODEL is not None:
            return _CACHED_MODEL, _CACHED_DEVICE

        weights_path = _find_weights_path()
        if weights_path is None and auto_download:
            res = download_model_weights()
            if res.get("downloaded"):
                weights_path = Path(res["path"])

        if weights_path is None:
            return None, None

        from app.services.deepfake_engine.cnn_model import DeepfakeCNN

        device = _get_device()
        state = torch.load(str(weights_path), map_location=device, weights_only=True)
        use_freq = any(k.startswith("freq_branch.") for k in state.keys())
        model = DeepfakeCNN(use_frequency=use_freq, pretrained=False).to(device)
        model.load_state_dict(state)
        model.eval()

        _CACHED_MODEL = model
        _CACHED_DEVICE = device
        _CACHED_PATH = weights_path
        _CACHED_USE_FREQ = use_freq
        logger.info("DeepShield EfficientNet-B0 loaded from %s on %s", weights_path, device)
        return _CACHED_MODEL, _CACHED_DEVICE


def get_transform():
    if not TORCH_AVAILABLE:
        return None
    return transforms.Compose([
        transforms.Resize((IMAGE_SIZE, IMAGE_SIZE)),
        transforms.ToTensor(),
        transforms.Normalize(mean=NORMALIZE_MEAN, std=NORMALIZE_STD),
    ])


def get_demo_sample_path(sample_type: str) -> Optional[Path]:
    """Return path to bundled real_demo.png or fake_demo.png."""
    key = "real" if sample_type.lower().strip() == "real" else "fake"
    path = BACKEND_ASSETS_SAMPLES / f"{key}_demo.png"
    return path if path.is_file() else None


def get_deepfake_status() -> Dict[str, Any]:
    """Return diagnostic readiness of the DeepShield engine."""
    weights_path = _find_weights_path()
    real_demo = get_demo_sample_path("real")
    fake_demo = get_demo_sample_path("fake")
    return {
        "torch_available": TORCH_AVAILABLE,
        "opencv_available": CV2_AVAILABLE,
        "weights_present": weights_path is not None,
        "weights_path": str(weights_path) if weights_path else None,
        "model_loaded": _CACHED_MODEL is not None,
        "device": str(_CACHED_DEVICE or _get_device() or "cpu"),
        "model_name": "DeepShield EfficientNet-B0" + (" + FFT" if _CACHED_USE_FREQ else ""),
        "architecture": "EfficientNet-B0 CNN + Grad-CAM + 2D FFT Spectrum",
        "demo_samples_available": bool(real_demo and fake_demo),
        "video_supported": CV2_AVAILABLE,
    }


def _pil_to_bgr(pil_img: Image.Image) -> np.ndarray:
    rgb = np.asarray(pil_img.convert("RGB"), dtype=np.uint8)
    return rgb[:, :, ::-1].copy()


def _bgr_to_b64_uri(bgr: np.ndarray, max_width: int = 640) -> str:
    h, w = bgr.shape[:2]
    if w > max_width:
        scale = max_width / float(w)
        new_h = max(1, int(h * scale))
        if CV2_AVAILABLE:
            bgr = cv2.resize(bgr, (max_width, new_h))
        else:
            rgb_pil = Image.fromarray(bgr[:, :, ::-1]).resize((max_width, new_h), Image.BILINEAR)
            bgr = _pil_to_bgr(rgb_pil)

    rgb = bgr[:, :, ::-1]
    pil_img = Image.fromarray(rgb)
    buf = io.BytesIO()
    pil_img.save(buf, format="PNG")
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    return f"data:image/png;base64,{b64}"


def _clarity_info(prob_real: float) -> Tuple[str, str]:
    margin_pct = abs(prob_real - 0.5) * 100.0
    if margin_pct >= 40.0:
        return "High", f"High ({margin_pct:.0f}% away from 50/50 borderline)"
    if margin_pct >= 20.0:
        return "Moderate", f"Moderate ({margin_pct:.0f}% away from 50/50 borderline)"
    return "Low (near borderline)", f"Low ({margin_pct:.0f}% away from 50/50 borderline)"


def _face_status_text(face_count: int) -> str:
    if face_count < 0:
        return "Face detection skipped (OpenCV unavailable)."
    if face_count == 0:
        return (
            "No clear face detected in this frame. DeepShield is trained on face images, "
            "so results on non-face or heavily obscured photos may be less reliable."
        )
    if face_count == 1:
        return "1 frontal face detected."
    return f"{face_count} faces detected — full frame evaluated (enable Grad-CAM to see focal regions)."


def _trust_decision_for_risk(deepfake_risk: int, display_label: str) -> Dict[str, str]:
    if display_label == "Fake" or deepfake_risk >= 65:
        return {
            "decision": "BLOCK",
            "risk_level": "HIGH",
            "action_text": "High probability of synthetic/manipulated media. Do not trust or forward unverified.",
        }
    if display_label == "Uncertain" or deepfake_risk >= 40:
        return {
            "decision": "ASK_CONFIRMATION",
            "risk_level": "MEDIUM",
            "action_text": "Borderline authenticity score (40–60%). Inspect Grad-CAM heatmap and verify source.",
        }
    return {
        "decision": "ALLOW",
        "risk_level": "LOW",
        "action_text": "Media appears consistent with authentic facial imagery.",
    }


def _heuristic_fallback_score(pil_img: Image.Image, high_freq_ratio: float) -> float:
    """Fallback probability P(Real) estimation when neural weights are unavailable."""
    gray = pil_img.convert("L")
    stat = ImageStat.Stat(gray)
    stddev = stat.stddev[0] if stat.stddev else 0.0

    prob_real = 0.72
    if stddev < 8.0:
        prob_real -= 0.28
    elif stddev < 18.0:
        prob_real -= 0.12

    if high_freq_ratio > 0.72 or high_freq_ratio < 0.35:
        prob_real -= 0.15

    w, h = pil_img.size
    if w < 120 or h < 120:
        prob_real -= 0.10

    return float(max(0.05, min(0.95, prob_real)))


def analyze_deepfake_image(
    file_bytes: bytes,
    filename: str = "image.png",
    gradcam: bool = True,
    alpha: float = 0.5,
    crop_face: bool = False,
    auto_download: bool = False,
) -> Dict[str, Any]:
    """
    Analyze an uploaded image with DeepShield EfficientNet-B0, Grad-CAM,
    face detection, and 2D FFT spectral inspection.
    """
    if not file_bytes:
        raise ValueError("Empty image payload.")

    t0 = time.perf_counter()
    pil_img = Image.open(io.BytesIO(file_bytes)).convert("RGB")
    orig_w, orig_h = pil_img.size
    orig_bgr = _pil_to_bgr(pil_img)

    face_count = count_faces(orig_bgr)
    infer_bgr = detect_and_crop_face(orig_bgr) if crop_face else orig_bgr
    infer_pil = Image.fromarray(infer_bgr[:, :, ::-1])

    high_freq_ratio, fft_spectrum_b64 = compute_fft_analysis(infer_pil)

    model, device = get_deepfake_model(auto_download=auto_download)
    gradcam_overlay_b64: Optional[str] = None
    gradcam_heatmap_b64: Optional[str] = None
    focus_stats: Optional[Dict[str, float]] = None

    if model is not None and TORCH_AVAILABLE:
        transform = get_transform()
        tensor = transform(infer_pil).unsqueeze(0).to(device)
        with torch.no_grad():
            logit = float(model(tensor)[0, 0].item())
        prob_real = float(torch.sigmoid(torch.tensor(logit)).item())
        engine_mode = "efficientnet-b0-neural"
        model_name = "DeepShield EfficientNet-B0" + (" + FFT" if _CACHED_USE_FREQ else "")

        if gradcam:
            try:
                heatmap = generate_gradcam(
                    model, tensor, target_layer=model.backbone.features[-1]
                )
                overlay_bgr = overlay_heatmap(heatmap, infer_bgr, alpha=alpha)
                heatmap_bgr = heatmap_to_colormap(heatmap)
                gradcam_overlay_b64 = _bgr_to_b64_uri(overlay_bgr)
                gradcam_heatmap_b64 = _bgr_to_b64_uri(heatmap_bgr)

                flat = heatmap.flatten()
                nonzero = flat[flat > 0]
                focus_stats = {
                    "mean_focus": round(float(np.mean(nonzero)) if nonzero.size else 0.0, 4),
                    "high_focus_pct": round(float(np.mean(flat >= 0.6) * 100.0), 1),
                }
            except Exception as exc:
                logger.warning("Grad-CAM generation skipped: %s", exc)
    else:
        prob_real = _heuristic_fallback_score(infer_pil, high_freq_ratio)
        engine_mode = "forensic-fft-fallback"
        model_name = "Forensic + FFT Fallback (download weights for EfficientNet-B0)"

    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 1)

    prob_fake = 1.0 - prob_real
    raw_label = "Real" if prob_real >= 0.5 else "Fake"
    display_label = "Uncertain" if 0.40 <= prob_real <= 0.60 else raw_label
    confidence = prob_real if raw_label == "Real" else prob_fake
    deepfake_risk = int(round(prob_fake * 100))
    clarity_level, clarity_detail = _clarity_info(prob_real)
    trust_gate = _trust_decision_for_risk(deepfake_risk, display_label)

    signals = [
        {
            "signal": "Neural Face Authenticity (EfficientNet-B0)" if model is not None else "Forensic Texture Heuristic",
            "score": deepfake_risk,
            "detail": (
                f"Real likelihood {prob_real:.1%} vs Fake likelihood {prob_fake:.1%} "
                f"({clarity_level} clarity)."
            ),
        },
        {
            "signal": "Face Detection Check",
            "score": 15 if face_count >= 1 else 45,
            "detail": _face_status_text(face_count),
        },
        {
            "signal": "2D FFT Spectral Energy",
            "score": int(round(high_freq_ratio * 100)),
            "detail": f"High-frequency spectral energy ratio: {high_freq_ratio:.2%}.",
        },
    ]

    return {
        "available": True,
        "media_type": "image",
        "filename": filename,
        "dimensions": {"width": orig_w, "height": orig_h},
        "engine_mode": engine_mode,
        "model": model_name,
        "model_loaded": model is not None,
        "device": str(device or "cpu"),
        "label": raw_label,
        "display_label": display_label,
        "confidence": round(confidence, 4),
        "prob_real": round(prob_real, 4),
        "prob_fake": round(prob_fake, 4),
        "deepfake_risk": deepfake_risk,
        "clarity": clarity_level,
        "clarity_detail": clarity_detail,
        "face_count": face_count,
        "face_status": _face_status_text(face_count),
        "high_freq_ratio": high_freq_ratio,
        "inference_time_ms": elapsed_ms,
        "focus_stats": focus_stats,
        "trust_firewall": trust_gate,
        "signals": signals,
        "original_preview_b64": _bgr_to_b64_uri(infer_bgr),
        "gradcam_overlay_b64": gradcam_overlay_b64,
        "gradcam_heatmap_b64": gradcam_heatmap_b64,
        "fft_spectrum_b64": fft_spectrum_b64,
        "explanation": (
            f"DeepShield assessed '{filename}' as {display_label} "
            f"(Real: {prob_real:.1%}, Fake: {prob_fake:.1%}). {trust_gate['action_text']}"
        ),
    }


def build_demo_video_bytes() -> bytes:
    """Build a lightweight 8-frame demo AVI clip from real_demo.png for quick video testing."""
    if not CV2_AVAILABLE:
        raise RuntimeError("OpenCV (cv2) is required to build/process video clips.")

    sample_path = get_demo_sample_path("real")
    base = cv2.imread(str(sample_path)) if sample_path else None
    if base is None:
        base = np.full((224, 224, 3), 120, dtype=np.uint8)
    else:
        base = cv2.resize(base, (224, 224))

    with tempfile.NamedTemporaryFile(delete=False, suffix=".avi") as tmp:
        tmp_path = tmp.name

    try:
        fourcc = cv2.VideoWriter_fourcc(*"MJPG")
        writer = cv2.VideoWriter(tmp_path, fourcc, 4.0, (224, 224))
        for i in range(8):
            frame = np.roll(base, shift=i * 2, axis=1)
            writer.write(frame)
        writer.release()
        with open(tmp_path, "rb") as f:
            return f.read()
    finally:
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)


def analyze_deepfake_video(
    video_bytes: bytes,
    filename: str = "video.mp4",
    num_frames: int = 16,
    gradcam: bool = True,
    alpha: float = 0.5,
    auto_download: bool = False,
) -> Dict[str, Any]:
    """
    Sample num_frames evenly across a video, classify each frame with DeepShield,
    and return aggregated verdict + timeline + suspicious frame Grad-CAM previews.
    """
    if not CV2_AVAILABLE:
        raise RuntimeError("OpenCV (cv2) is not installed; video frame extraction is unavailable.")
    if not video_bytes:
        raise ValueError("Empty video payload.")

    t0 = time.perf_counter()
    num_frames = max(1, min(64, int(num_frames)))
    suffix = Path(filename).suffix.lower() or ".mp4"

    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp.write(video_bytes)
        tmp_path = tmp.name

    try:
        cap = cv2.VideoCapture(tmp_path)
        if not cap.isOpened():
            raise ValueError(f"Cannot decode video file '{filename}'.")

        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        fps = float(cap.get(cv2.CAP_PROP_FPS) or 0.0)
        if total_frames <= 0:
            cap.release()
            raise ValueError("Video has no readable frames.")

        sample_count = min(num_frames, total_frames)
        indices = [int(i * total_frames / sample_count) for i in range(sample_count)]

        model, device = get_deepfake_model(auto_download=auto_download)
        transform = get_transform() if (model is not None and TORCH_AVAILABLE) else None

        frame_results: List[Dict[str, Any]] = []
        cached_frames: Dict[int, np.ndarray] = {}

        for idx in indices:
            cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
            ok, frame_bgr = cap.read()
            if not ok or frame_bgr is None:
                continue

            frame_rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
            pil_frame = Image.fromarray(frame_rgb)
            faces = count_faces(frame_bgr)

            if model is not None and transform is not None:
                tensor = transform(pil_frame).unsqueeze(0).to(device)
                with torch.no_grad():
                    logit = float(model(tensor)[0, 0].item())
                prob_real = float(torch.sigmoid(torch.tensor(logit)).item())
            else:
                high_freq, _ = compute_fft_analysis(pil_frame)
                prob_real = _heuristic_fallback_score(pil_frame, high_freq)

            prob_fake = 1.0 - prob_real
            lbl = "Real" if prob_real >= 0.5 else "Fake"
            disp_lbl = "Uncertain" if 0.40 <= prob_real <= 0.60 else lbl
            conf = prob_real if lbl == "Real" else prob_fake
            ts_sec = round(idx / fps, 2) if fps > 0 else 0.0

            frame_results.append({
                "frame_idx": idx,
                "timestamp_sec": ts_sec,
                "label": lbl,
                "display_label": disp_lbl,
                "confidence": round(conf, 4),
                "prob_real": round(prob_real, 4),
                "prob_fake": round(prob_fake, 4),
                "face_count": faces,
            })
            cached_frames[idx] = frame_bgr

        cap.release()

        if not frame_results:
            raise ValueError("Failed to extract readable frames from video.")

        avg_prob_real = sum(r["prob_real"] for r in frame_results) / len(frame_results)
        avg_prob_fake = 1.0 - avg_prob_real
        avg_confidence = sum(r["confidence"] for r in frame_results) / len(frame_results)
        real_frames = sum(1 for r in frame_results if r["label"] == "Real")
        fake_frames = len(frame_results) - real_frames

        majority_label = "Real" if real_frames > len(frame_results) / 2 else "Fake"
        display_label = "Uncertain" if 0.40 <= avg_prob_real <= 0.60 else majority_label
        deepfake_risk = int(round(avg_prob_fake * 100))
        clarity_level, clarity_detail = _clarity_info(avg_prob_real)
        trust_gate = _trust_decision_for_risk(deepfake_risk, display_label)

        # Build previews (+ Grad-CAM if enabled) for up to 4 most suspicious frames
        suspicious_sorted = sorted(frame_results, key=lambda r: r["prob_real"])[:4]
        suspicious_previews: List[Dict[str, Any]] = []
        for item in suspicious_sorted:
            f_bgr = cached_frames.get(item["frame_idx"])
            if f_bgr is None:
                continue
            preview_entry: Dict[str, Any] = {
                "frame_idx": item["frame_idx"],
                "timestamp_sec": item["timestamp_sec"],
                "label": item["label"],
                "display_label": item["display_label"],
                "prob_real": item["prob_real"],
                "confidence": item["confidence"],
                "thumbnail_b64": _bgr_to_b64_uri(f_bgr, max_width=360),
                "gradcam_overlay_b64": None,
            }
            if gradcam and model is not None and transform is not None:
                try:
                    f_rgb = cv2.cvtColor(f_bgr, cv2.COLOR_BGR2RGB)
                    tensor = transform(Image.fromarray(f_rgb)).unsqueeze(0).to(device)
                    hm = generate_gradcam(model, tensor, target_layer=model.backbone.features[-1])
                    ov_bgr = overlay_heatmap(hm, f_bgr, alpha=alpha)
                    preview_entry["gradcam_overlay_b64"] = _bgr_to_b64_uri(ov_bgr, max_width=360)
                except Exception:
                    pass
            suspicious_previews.append(preview_entry)

        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 1)
        face_counts = [r["face_count"] for r in frame_results if r["face_count"] >= 0]
        avg_faces = round(sum(face_counts) / len(face_counts), 1) if face_counts else -1

        return {
            "available": True,
            "media_type": "video",
            "filename": filename,
            "engine_mode": "efficientnet-b0-neural" if model is not None else "forensic-fft-fallback",
            "model": "DeepShield EfficientNet-B0" + (" + FFT" if _CACHED_USE_FREQ else "")
            if model is not None
            else "Forensic + FFT Fallback",
            "model_loaded": model is not None,
            "device": str(device or "cpu"),
            "label": majority_label,
            "display_label": display_label,
            "confidence": round(avg_confidence, 4),
            "prob_real": round(avg_prob_real, 4),
            "prob_fake": round(avg_prob_fake, 4),
            "deepfake_risk": deepfake_risk,
            "clarity": clarity_level,
            "clarity_detail": clarity_detail,
            "total_video_frames": total_frames,
            "fps": round(fps, 2),
            "frames_analyzed": len(frame_results),
            "real_frames": real_frames,
            "fake_frames": fake_frames,
            "avg_face_count": avg_faces,
            "inference_time_ms": elapsed_ms,
            "trust_firewall": trust_gate,
            "frame_results": frame_results,
            "suspicious_frames": suspicious_previews,
            "explanation": (
                f"Analyzed {len(frame_results)} frames from '{filename}': "
                f"{display_label} (Avg Real: {avg_prob_real:.1%}, Fake frames: {fake_frames}/{len(frame_results)}). "
                f"{trust_gate['action_text']}"
            ),
        }
    finally:
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)
