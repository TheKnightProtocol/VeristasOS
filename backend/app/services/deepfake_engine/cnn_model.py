"""
DeepfakeCNN model architecture (EfficientNet-B0 + optional FrequencyBranch).
Compatible with Project-007 / DeepShield saved checkpoints.
"""

from __future__ import annotations

import torch
import torch.nn as nn
from torchvision.models import EfficientNet_B0_Weights, efficientnet_b0

from app.services.deepfake_engine.frequency_branch import FrequencyBranch


class DeepfakeCNN(nn.Module):
    """
    Deepfake detector built on an EfficientNet-B0 backbone.

    - use_frequency=False (default): EfficientNet-B0 (1280) -> Dropout(0.4) -> Linear(1280 -> 1)
    - use_frequency=True: EfficientNet-B0 (1280) + FrequencyBranch (128) -> Linear(1408 -> 256 -> 1)
    """

    def __init__(self, use_frequency: bool = False, pretrained: bool = False) -> None:
        super().__init__()
        self.use_frequency = use_frequency

        weights = EfficientNet_B0_Weights.IMAGENET1K_V1 if pretrained else None
        self.backbone = efficientnet_b0(weights=weights)
        in_features = self.backbone.classifier[1].in_features  # 1280

        if use_frequency:
            self.freq_branch = FrequencyBranch()
            self.backbone.classifier = nn.Identity()
            self.head = nn.Sequential(
                nn.Linear(in_features + 128, 256),
                nn.ReLU(inplace=True),
                nn.Dropout(p=0.4),
                nn.Linear(256, 1),
            )
        else:
            self.backbone.classifier = nn.Sequential(
                nn.Dropout(p=0.4, inplace=True),
                nn.Linear(in_features, 1),
            )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        if self.use_frequency:
            spatial_features = self.backbone(x)
            freq_features = self.freq_branch(x)
            fused = torch.cat([spatial_features, freq_features], dim=1)
            return self.head(fused)
        return self.backbone(x)
