"""
Detector Factory for DeepShield-VERITAS (`app/detectors/__init__.py`).

Selects `MockDetector` or cached `TorchDetector` singleton based on `DETECTOR_BACKEND=mock|torch`,
and exposes runtime status metadata for `/health`.
"""
from __future__ import annotations

from typing import Any, Dict

from app.config import settings
from app.detectors.base import BaseDetector
from app.detectors.mock import MockDetector
from app.detectors.torch_models import TorchDetector, get_torch_detector_singleton


def get_detector() -> BaseDetector:
    """Instantiate or return the configured deepfake detector backend."""
    backend = settings.DETECTOR_BACKEND.strip().lower()
    if backend == "torch":
        return get_torch_detector_singleton()
    return MockDetector()


def get_detector_status() -> Dict[str, Any]:
    """Return actual detector readiness for the `/health` endpoint."""
    configured = settings.DETECTOR_BACKEND.strip().lower()
    if configured == "torch":
        det = get_torch_detector_singleton()
        any_real = bool(det._image_ready or det._audio_ready)
        return {
            "configuredBackend": "torch",
            "detectorBackend": "torch" if any_real else "mock (torch fallback)",
            "simulated": not any_real,
            "modelsLoaded": {
                "image": bool(det._image_ready),
                "audio": bool(det._audio_ready),
            },
            "imageModelId": settings.HF_IMAGE_MODEL_ID,
            "audioModelId": settings.HF_AUDIO_MODEL_ID,
        }
    return {
        "configuredBackend": "mock",
        "detectorBackend": "mock",
        "simulated": True,
        "modelsLoaded": {
            "image": False,
            "audio": False,
        },
        "imageModelId": settings.HF_IMAGE_MODEL_ID,
        "audioModelId": settings.HF_AUDIO_MODEL_ID,
    }


__all__ = [
    "BaseDetector",
    "MockDetector",
    "TorchDetector",
    "get_detector",
    "get_detector_status",
    "get_torch_detector_singleton",
]
