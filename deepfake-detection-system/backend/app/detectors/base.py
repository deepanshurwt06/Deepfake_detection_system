"""
Abstract Base Detector Interface for DeepShield.

All model backends (MockDetector, TorchDetector, ONNX/TensorFlow adapters)
must inherit from `BaseDetector` and return dictionaries matching Contracts
2.3 (image), 2.4 (video), and 2.5 (audio).
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Dict


class BaseDetector(ABC):
    """Abstract base class for pluggable multimodal deepfake detectors."""

    @abstractmethod
    def predict(self, ctx: Dict[str, Any]) -> Dict[str, Any]:
        """
        Run deepfake detection for the modality specified in `ctx["mediaType"]`.

        Parameters:
            ctx: Job context dictionary (Contract 2.1 + internal metadata).

        Returns:
            Dictionary matching Contract 2.3 (image), 2.4 (video), or 2.5 (audio).
        """
        raise NotImplementedError
