"""
2D FFT Frequency-domain branch and spectral visualization helpers for DeepShield.
Detects GAN/diffusion upsampling grid artifacts in the centered log-magnitude FFT spectrum.
"""

from __future__ import annotations

import base64
import io

import numpy as np
from PIL import Image

try:
    import torch
    import torch.nn as nn
    import torch.nn.functional as F
    import torch.fft
    TORCH_AVAILABLE = True
except Exception:
    TORCH_AVAILABLE = False


if TORCH_AVAILABLE:
    class FrequencyBranch(nn.Module):
        """
        Processes the centered, log1p-compressed 2D FFT magnitude spectrum of an image
        through a lightweight conv stack into a 128-dim frequency feature vector.
        """

        def __init__(self) -> None:
            super().__init__()
            self.conv1 = nn.Conv2d(3, 32, kernel_size=3, padding=1)
            self.bn1 = nn.BatchNorm2d(32)
            self.conv2 = nn.Conv2d(32, 64, kernel_size=3, padding=1)
            self.bn2 = nn.BatchNorm2d(64)
            self.pool = nn.MaxPool2d(2, 2)
            # 224 -> 112 -> 56
            self.fc = nn.Linear(64 * 56 * 56, 128)
            self.bn_fc = nn.BatchNorm1d(128)

        def forward(self, x: torch.Tensor) -> torch.Tensor:
            magnitude = torch.abs(torch.fft.fft2(x))
            magnitude = torch.fft.fftshift(magnitude)
            magnitude = torch.log1p(magnitude)

            out = self.pool(F.relu(self.bn1(self.conv1(magnitude))))
            out = self.pool(F.relu(self.bn2(self.conv2(out))))
            out = out.view(out.size(0), -1)
            out = F.relu(self.bn_fc(self.fc(out)))
            return out


def compute_fft_analysis(pil_image: Image.Image) -> tuple[float, str]:
    """
    Compute the centered 2D FFT log-magnitude spectrum for visual inspection
    and return (high_freq_ratio, base64_png_data_uri).
    """
    gray = pil_image.convert("L").resize((224, 224))
    arr = np.asarray(gray, dtype=np.float32)

    f = np.fft.fft2(arr)
    fshift = np.fft.fftshift(f)
    magnitude = np.log1p(np.abs(fshift))

    # Measure high-frequency vs total energy outside central 28x28 DC radius
    h, w = magnitude.shape
    cy, cx = h // 2, w // 2
    yy, xx = np.ogrid[:h, :w]
    dist = np.sqrt((yy - cy) ** 2 + (xx - cx) ** 2)
    high_mask = dist >= 40
    total_energy = float(np.sum(magnitude)) + 1e-8
    high_energy = float(np.sum(magnitude[high_mask]))
    high_freq_ratio = round(high_energy / total_energy, 4)

    # Normalize to 0-255 for visualization
    m_min, m_max = float(magnitude.min()), float(magnitude.max())
    norm = ((magnitude - m_min) / (m_max - m_min + 1e-8) * 255.0).astype(np.uint8)

    try:
        import cv2
        colored_bgr = cv2.applyColorMap(norm, cv2.COLORMAP_INFERNO)
        colored_rgb = cv2.cvtColor(colored_bgr, cv2.COLOR_BGR2RGB)
        vis_img = Image.fromarray(colored_rgb)
    except Exception:
        vis_img = Image.fromarray(norm).convert("RGB")

    buf = io.BytesIO()
    vis_img.save(buf, format="PNG")
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    return high_freq_ratio, f"data:image/png;base64,{b64}"
