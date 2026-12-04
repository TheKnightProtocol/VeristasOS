"""
Grad-CAM explainability module and heatmap overlay utilities.
Highlights which facial regions influenced the DeepfakeCNN prediction.
"""

from __future__ import annotations

import numpy as np
import torch
import torch.nn.functional as F

try:
    import cv2
    CV2_AVAILABLE = True
except Exception:
    cv2 = None  # type: ignore
    CV2_AVAILABLE = False


def generate_gradcam(model, image_tensor: torch.Tensor, target_layer=None) -> np.ndarray:
    """
    Compute a normalized [0, 1] Grad-CAM heatmap for a single image tensor (1, C, H, W).
    """
    if target_layer is None:
        target_layer = getattr(model, "conv2", None)
        if target_layer is None and hasattr(model, "backbone") and hasattr(model.backbone, "features"):
            target_layer = model.backbone.features[-1]
    if target_layer is None:
        raise ValueError("target_layer must be provided or model must expose backbone.features[-1].")

    device = next(model.parameters()).device
    tensor = image_tensor.clone().detach().to(device)
    if tensor.dim() == 3:
        tensor = tensor.unsqueeze(0)
    tensor.requires_grad_(True)

    activations = []
    gradients = []

    def save_activation(_module, _inp, output):
        activations.append(output)

    def save_gradient(_module, _grad_in, grad_out):
        gradients.append(grad_out[0])

    fwd_handle = target_layer.register_forward_hook(save_activation)
    bwd_handle = target_layer.register_full_backward_hook(save_gradient)

    try:
        with torch.enable_grad():
            model.zero_grad(set_to_none=True)
            output = model(tensor)
            score = output[0, 0]
            score.backward()
    finally:
        fwd_handle.remove()
        bwd_handle.remove()

    if not activations or not gradients:
        raise RuntimeError("Grad-CAM failed to capture activations or gradients.")

    act = activations[0]
    grad = gradients[0]

    weights = grad.mean(dim=(2, 3))
    cam = (weights.unsqueeze(-1).unsqueeze(-1) * act).sum(dim=1, keepdim=True)
    cam = F.relu(cam).squeeze(0).squeeze(0).detach().cpu().numpy()

    h, w = tensor.shape[2], tensor.shape[3]
    cam_t = torch.from_numpy(cam).float().unsqueeze(0).unsqueeze(0)
    cam_t = F.interpolate(cam_t, size=(h, w), mode="bilinear", align_corners=False)
    cam_resized = cam_t.squeeze().numpy()

    cam_resized = np.maximum(cam_resized, 0)
    max_val = float(cam_resized.max())
    if max_val > 0:
        cam_resized = cam_resized / max_val
    return cam_resized.astype(np.float32)


def _jet_colormap_fallback(heatmap_uint8: np.ndarray) -> np.ndarray:
    """Pure-NumPy JET colormap approximation returning BGR uint8 image if OpenCV is absent."""
    x = heatmap_uint8.astype(np.float32) / 255.0
    r = np.clip(1.5 - np.abs(4.0 * x - 3.0), 0.0, 1.0)
    g = np.clip(1.5 - np.abs(4.0 * x - 2.0), 0.0, 1.0)
    b = np.clip(1.5 - np.abs(4.0 * x - 1.0), 0.0, 1.0)
    bgr = np.stack([b, g, r], axis=-1)
    return (bgr * 255.0).astype(np.uint8)


def heatmap_to_colormap(heatmap: np.ndarray) -> np.ndarray:
    """Convert a [0, 1] float heatmap to a BGR JET colormap uint8 image."""
    heatmap_uint8 = (np.clip(heatmap, 0.0, 1.0) * 255.0).astype(np.uint8)
    if CV2_AVAILABLE:
        return cv2.applyColorMap(heatmap_uint8, cv2.COLORMAP_JET)
    return _jet_colormap_fallback(heatmap_uint8)


def overlay_heatmap(heatmap: np.ndarray, image_bgr: np.ndarray, alpha: float = 0.5) -> np.ndarray:
    """Blend a [0, 1] Grad-CAM heatmap over a BGR image with factor alpha."""
    alpha = max(0.0, min(1.0, float(alpha)))
    if heatmap.shape[:2] != image_bgr.shape[:2]:
        if CV2_AVAILABLE:
            heatmap = cv2.resize(heatmap, (image_bgr.shape[1], image_bgr.shape[0]))
        else:
            from PIL import Image
            hm_img = Image.fromarray((np.clip(heatmap, 0.0, 1.0) * 255.0).astype(np.uint8))
            hm_img = hm_img.resize((image_bgr.shape[1], image_bgr.shape[0]), Image.BILINEAR)
            heatmap = np.asarray(hm_img, dtype=np.float32) / 255.0

    heatmap_colored = heatmap_to_colormap(heatmap)
    if CV2_AVAILABLE:
        return cv2.addWeighted(heatmap_colored, alpha, image_bgr, 1.0 - alpha, 0)
    blended = alpha * heatmap_colored.astype(np.float32) + (1.0 - alpha) * image_bgr.astype(np.float32)
    return np.clip(blended, 0, 255).astype(np.uint8)
