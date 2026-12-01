"""
DeepShield-VERITAS Configuration Module (`app/config.py`).

Loads environment variables from `.env` (in backend/ or project root) and exposes
a typed Settings object across all backend layers without hardcoded localhost URLs.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional, Set

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
WORKSPACE_ROOT = PROJECT_ROOT.parent

# Load root .env first (if present), then backend/.env
if (WORKSPACE_ROOT / ".env").exists():
    load_dotenv(WORKSPACE_ROOT / ".env")
if (PROJECT_ROOT / ".env").exists():
    load_dotenv(PROJECT_ROOT / ".env", override=True)


def _parse_bool(val: Optional[str], default: bool = False) -> bool:
    if val is None:
        return default
    return val.strip().lower() in {"1", "true", "yes", "on"}


def _parse_csv(val: Optional[str], default: List[str]) -> List[str]:
    if not val:
        return default
    items = [item.strip() for item in val.split(",") if item.strip()]
    return items or default


def _resolve_sqlite_path() -> Path:
    raw_db_url = os.getenv("DATABASE_URL", "").strip()
    if raw_db_url.startswith("sqlite:///"):
        rel_or_abs = raw_db_url.replace("sqlite:///", "", 1)
        p = Path(rel_or_abs)
        if not p.is_absolute():
            p = (PROJECT_ROOT / p).resolve()
        return p
    raw_path = os.getenv("SQLITE_DB_PATH", "").strip()
    if raw_path:
        p = Path(raw_path)
        if not p.is_absolute():
            p = (PROJECT_ROOT / p).resolve()
        return p
    return (PROJECT_ROOT / "deepshield.db").resolve()


@dataclass
class Settings:
    """Centralized application settings loaded from environment variables."""

    # App info
    APP_NAME: str = field(
        default_factory=lambda: os.getenv("APP_NAME", "DeepShield-VERITAS API")
    )
    APP_VERSION: str = field(
        default_factory=lambda: os.getenv("APP_VERSION", "1.0.0")
    )
    API_V1_PREFIX: str = field(
        default_factory=lambda: os.getenv("API_V1_PREFIX", "/api/v1")
    )
    DEBUG: bool = field(
        default_factory=lambda: _parse_bool(os.getenv("DEBUG"), False)
    )
    HOST: str = field(
        default_factory=lambda: os.getenv("HOST", os.getenv("BACKEND_HOST", "0.0.0.0"))
    )
    PORT: int = field(
        default_factory=lambda: int(os.getenv("PORT", os.getenv("BACKEND_PORT", "8000")))
    )

    # SQLite Database Path
    SQLITE_DB_PATH: Path = field(default_factory=_resolve_sqlite_path)

    # CORS Origins (loaded from CORS_ORIGINS env var; defaults to "*" if unset)
    CORS_ORIGINS: List[str] = field(
        default_factory=lambda: _parse_csv(os.getenv("CORS_ORIGINS"), ["*"])
    )

    # Storage & upload constraints
    SHARED_STORAGE_DIR: Path = field(
        default_factory=lambda: Path(
            os.getenv("SHARED_STORAGE_DIR", str(PROJECT_ROOT / "shared_storage"))
        ).resolve()
    )
    MAX_UPLOAD_SIZE_MB: int = field(
        default_factory=lambda: int(os.getenv("MAX_UPLOAD_SIZE_MB", "100"))
    )

    # Preprocessing configuration
    VIDEO_MAX_FRAMES: int = field(
        default_factory=lambda: int(os.getenv("VIDEO_MAX_FRAMES", "16"))
    )
    VIDEO_FRAME_INTERVAL_SEC: float = field(
        default_factory=lambda: float(os.getenv("VIDEO_FRAME_INTERVAL_SEC", "1.0"))
    )
    AUDIO_SAMPLE_RATE: int = field(
        default_factory=lambda: int(os.getenv("AUDIO_SAMPLE_RATE", "16000"))
    )

    # Detector layer configuration ("torch" for pre-trained HF models, "mock" for deterministic OpenCV/DSP simulation)
    DETECTOR_BACKEND: str = field(
        default_factory=lambda: os.getenv("DETECTOR_BACKEND", "mock").strip().lower()
    )
    FORCE_VERDICT: str = field(
        default_factory=lambda: os.getenv("FORCE_VERDICT", "").strip().upper()
    )
    TORCH_WEIGHTS_DIR: Path = field(
        default_factory=lambda: Path(
            os.getenv("TORCH_WEIGHTS_DIR", str(PROJECT_ROOT / "weights"))
        ).resolve()
    )
    TORCH_DEVICE: str = field(
        default_factory=lambda: os.getenv("TORCH_DEVICE", "auto")
    )
    HF_IMAGE_MODEL_ID: str = field(
        default_factory=lambda: os.getenv(
            "HF_IMAGE_MODEL_ID", "dima806/deepfake_vs_real_image_detection"
        )
    )
    HF_AUDIO_MODEL_ID: str = field(
        default_factory=lambda: os.getenv(
            "HF_AUDIO_MODEL_ID", "MelodyMachine/Deepfake-audio-detection-V2"
        )
    )

    # Multimodal fusion weights
    WEIGHT_VIDEO: float = field(
        default_factory=lambda: float(os.getenv("WEIGHT_VIDEO", "0.35"))
    )
    WEIGHT_IMAGE: float = field(
        default_factory=lambda: float(os.getenv("WEIGHT_IMAGE", "0.35"))
    )
    WEIGHT_AUDIO: float = field(
        default_factory=lambda: float(os.getenv("WEIGHT_AUDIO", "0.25"))
    )
    WEIGHT_FORENSICS: float = field(
        default_factory=lambda: float(os.getenv("WEIGHT_FORENSICS", "0.20"))
    )
    WEIGHT_XAI: float = field(
        default_factory=lambda: float(os.getenv("WEIGHT_XAI", "0.20"))
    )

    # Allowed file extensions by modality (aligned with VERITAS Next.js frontend)
    ALLOWED_IMAGE_EXTENSIONS: Set[str] = field(
        default_factory=lambda: {
            ".jpg",
            ".jpeg",
            ".png",
            ".webp",
            ".gif",
            ".bmp",
            ".avif",
        }
    )
    ALLOWED_VIDEO_EXTENSIONS: Set[str] = field(
        default_factory=lambda: {
            ".mp4",
            ".webm",
            ".mov",
            ".mkv",
            ".avi",
            ".m4v",
        }
    )
    ALLOWED_AUDIO_EXTENSIONS: Set[str] = field(
        default_factory=lambda: {
            ".wav",
            ".mp3",
            ".ogg",
            ".flac",
            ".aac",
            ".m4a",
        }
    )

    @property
    def max_upload_bytes(self) -> int:
        return self.MAX_UPLOAD_SIZE_MB * 1024 * 1024


def get_settings() -> Settings:
    """Return a configured Settings instance."""
    cfg = Settings()
    cfg.SHARED_STORAGE_DIR.mkdir(parents=True, exist_ok=True)
    return cfg


settings = get_settings()
