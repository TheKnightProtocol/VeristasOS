"""
Face detection and cropping utilities using OpenCV Haar Cascades.
Gracefully falls back if OpenCV or cascade XML is unavailable.
"""

from __future__ import annotations

from typing import List, Tuple
import numpy as np

try:
    import cv2
    CV2_AVAILABLE = True
except Exception:
    cv2 = None  # type: ignore
    CV2_AVAILABLE = False

_CASCADE = None


def _get_cascade():
    global _CASCADE
    if not CV2_AVAILABLE or not hasattr(cv2, "CascadeClassifier") or not hasattr(cv2, "data"):
        return None
    if _CASCADE is None:
        try:
            cascade_path = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
            cascade = cv2.CascadeClassifier(cascade_path)
            if not cascade.empty():
                _CASCADE = cascade
        except Exception:
            return None
    return _CASCADE


def detect_faces_all(image_bgr: np.ndarray, min_face_ratio: float = 0.05) -> List[Tuple[int, int, int, int]]:
    """Return bounding boxes (x, y, w, h) for all frontal faces detected in a BGR image."""
    cascade = _get_cascade()
    if cascade is None or image_bgr is None or image_bgr.size == 0:
        return []

    h, w = image_bgr.shape[:2]
    gray = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2GRAY)
    gray = cv2.equalizeHist(gray)

    faces = cascade.detectMultiScale(
        gray,
        scaleFactor=1.1,
        minNeighbors=5,
        minSize=(max(16, int(w * min_face_ratio)), max(16, int(h * min_face_ratio))),
        flags=cv2.CASCADE_SCALE_IMAGE,
    )
    if len(faces) == 0:
        return []
    return [tuple(int(v) for v in f) for f in faces]


def count_faces(image_bgr: np.ndarray) -> int:
    """Count frontal faces in a BGR image. Returns -1 if OpenCV cascade is unavailable."""
    if not CV2_AVAILABLE or _get_cascade() is None:
        return -1
    try:
        return len(detect_faces_all(image_bgr))
    except Exception:
        return -1


def detect_and_crop_face(
    image_bgr: np.ndarray,
    padding: float = 0.20,
    min_face_ratio: float = 0.05,
) -> np.ndarray:
    """Detect the largest face in a BGR image and crop with padding; falls back to full image."""
    faces = detect_faces_all(image_bgr, min_face_ratio=min_face_ratio)
    if not faces:
        return image_bgr

    h, w = image_bgr.shape[:2]
    faces = sorted(faces, key=lambda f: f[2] * f[3], reverse=True)
    x, y, fw, fh = faces[0]
    pad_x = int(fw * padding)
    pad_y = int(fh * padding)
    x1 = max(0, x - pad_x)
    y1 = max(0, y - pad_y)
    x2 = min(w, x + fw + pad_x)
    y2 = min(h, y + fh + pad_y)
    return image_bgr[y1:y2, x1:x2]
