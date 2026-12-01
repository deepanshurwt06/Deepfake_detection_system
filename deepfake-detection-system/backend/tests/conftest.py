"""
Pytest Configuration and Media Fixtures (`tests/conftest.py`).

Generates real in-memory JPEG image, AVI video, and 16kHz PCM WAV audio fixtures
and configures an isolated temporary SQLite database and storage directory per test session.
"""
from __future__ import annotations

import io
import math
import struct
import tempfile
import wave
from pathlib import Path
from typing import Generator

import cv2
import numpy as np
import pytest
from fastapi.testclient import TestClient

from app.config import settings
from app.database import init_db
from app.main import create_app


@pytest.fixture(scope="session", autouse=True)
def _isolated_test_env() -> Generator[None, None, None]:
    with tempfile.TemporaryDirectory(prefix="deepshield_test_") as tmp_dir:
        base = Path(tmp_dir)
        settings.SQLITE_DB_PATH = base / "test_deepshield.db"
        settings.SHARED_STORAGE_DIR = base / "shared_storage"
        settings.SHARED_STORAGE_DIR.mkdir(parents=True, exist_ok=True)
        settings.DETECTOR_BACKEND = "mock"
        settings.MAX_UPLOAD_SIZE_MB = 100
        init_db()
        yield


@pytest.fixture()
def client() -> TestClient:
    app = create_app()
    with TestClient(app) as tc:
        yield tc


@pytest.fixture()
def sample_image_bytes() -> bytes:
    """Create a synthetic portrait-like 256x256 BGR image encoded as JPEG."""
    img = np.full((256, 256, 3), 210, dtype=np.uint8)
    # Draw face oval, eyes, nose, and mouth so OpenCV/Grad-CAM have spatial structure
    cv2.ellipse(img, (128, 128), (64, 84), 0, 0, 360, (175, 195, 225), -1)
    cv2.circle(img, (104, 105), 10, (40, 40, 40), -1)
    cv2.circle(img, (152, 105), 10, (40, 40, 40), -1)
    cv2.ellipse(img, (128, 162), (26, 12), 0, 0, 180, (70, 70, 180), 3)
    ok, buf = cv2.imencode(".jpg", img)
    assert ok
    return buf.tobytes()


@pytest.fixture()
def sample_video_bytes(tmp_path: Path) -> bytes:
    """Create a synthetic 3-second 10fps MJPG .avi video clip."""
    video_path = tmp_path / "sample_clip.avi"
    fourcc = cv2.VideoWriter_fourcc(*"MJPG")
    writer = cv2.VideoWriter(str(video_path), fourcc, 10.0, (240, 180))
    for i in range(30):
        frame = np.full((180, 240, 3), 180, dtype=np.uint8)
        cx = 100 + int(20 * math.sin(i * 0.3))
        cv2.circle(frame, (cx, 90), 38, (150, 180, 220), -1)
        cv2.circle(frame, (cx - 12, 80), 5, (30, 30, 30), -1)
        cv2.circle(frame, (cx + 12, 80), 5, (30, 30, 30), -1)
        cv2.ellipse(frame, (cx, 106), (14, 6 + (i % 4)), 0, 0, 180, (50, 50, 170), -1)
        writer.write(frame)
    writer.release()
    return video_path.read_bytes()


@pytest.fixture()
def sample_audio_bytes() -> bytes:
    """Create a synthetic 2-second 16kHz mono PCM .wav audio clip."""
    sr = 16000
    duration_sec = 2.0
    n_samples = int(sr * duration_sec)
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        frames = bytearray()
        for i in range(n_samples):
            t = i / float(sr)
            # Combine 220Hz fundamental + 440Hz + 880Hz harmonics
            val = (
                0.45 * math.sin(2.0 * math.pi * 220.0 * t)
                + 0.25 * math.sin(2.0 * math.pi * 440.0 * t)
                + 0.15 * math.sin(2.0 * math.pi * 880.0 * t)
            )
            pcm = int(max(-32767, min(32767, val * 28000)))
            frames.extend(struct.pack("<h", pcm))
        wf.writeframes(bytes(frames))
    return buf.getvalue()
