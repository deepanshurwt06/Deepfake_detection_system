"""
DeepShield-VERITAS Backend Runner (`run.py`).

Usage:
    python run.py

To pre-download and cache the real pre-trained Hugging Face models into ./weights/hf_cache:
    python run.py --download-models
"""
from __future__ import annotations

import sys

import uvicorn

from app.config import settings


def download_and_verify_models() -> None:
    """Pre-download and cache real pre-trained Vision Transformer and Wav2Vec2 models."""
    print("=" * 68)
    print("DeepShield-VERITAS — Pre-Trained Model Downloader & Verifier")
    print("=" * 68)
    from app.detectors.torch_models import get_torch_detector_singleton

    detector = get_torch_detector_singleton()
    print(
        f"Image/Video Model ({detector.image_model_id}): "
        f"{'READY' if detector._image_ready else 'FALLBACK (MockDetector)'}"
    )
    print(
        f"Audio Model       ({detector.audio_model_id}): "
        f"{'READY' if detector._audio_ready else 'FALLBACK (MockDetector)'}"
    )
    print("=" * 68)


if __name__ == "__main__":
    if "--download-models" in sys.argv:
        download_and_verify_models()
        sys.exit(0)

    print(
        f"Starting {settings.APP_NAME} v{settings.APP_VERSION} "
        f"on {settings.HOST}:{settings.PORT} (DETECTOR_BACKEND={settings.DETECTOR_BACKEND})"
    )
    uvicorn.run(
        "app.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
    )
