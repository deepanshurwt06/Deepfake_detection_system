"""
Media Validation and Preprocessing Service (`app/services/media.py`).

Detects media type (image, video, audio) from extension or MIME type, validates
supported formats and modality constraints, extracts sampled video frames via OpenCV
(respecting optional `sample_fps`), extracts/normalizes 16kHz mono WAV audio,
and produces the Contract 2.1 `jobContext` dictionary.
"""
from __future__ import annotations

import logging
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import cv2
from fastapi import HTTPException, status

from app.config import settings
from app.services.audio_utils import extract_or_convert_audio_to_wav
from app.services.heatmap import cv2_imread_unicode, cv2_imwrite_unicode
from app.services.storage import create_job_workspace

logger = logging.getLogger(__name__)


def detect_and_validate_media_type(
    filename: str,
    content_type: Optional[str] = None,
    expected_media_type: Optional[str] = None,
) -> str:
    """
    Determine whether `filename` is an `image`, `video`, or `audio` file based on
    configured allowed extensions (with MIME type fallback if extension is missing).
    Raises 415 Unsupported Media Type if unsupported or if it mismatches `expected_media_type`.
    """
    ext = Path(filename or "").suffix.lower()
    detected: Optional[str] = None

    if ext in settings.ALLOWED_IMAGE_EXTENSIONS:
        detected = "image"
    elif ext in settings.ALLOWED_VIDEO_EXTENSIONS:
        detected = "video"
    elif ext in settings.ALLOWED_AUDIO_EXTENSIONS:
        detected = "audio"
    elif not ext and content_type:
        ct = content_type.lower().strip()
        if ct.startswith("image/"):
            detected = "image"
        elif ct.startswith("video/"):
            detected = "video"
        elif ct.startswith("audio/"):
            detected = "audio"

    if detected is None:
        allowed_all = sorted(
            settings.ALLOWED_IMAGE_EXTENSIONS
            | settings.ALLOWED_VIDEO_EXTENSIONS
            | settings.ALLOWED_AUDIO_EXTENSIONS
        )
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=(
                f"Unsupported file format '{ext or content_type or 'unknown'}'. "
                f"Allowed extensions: {', '.join(allowed_all)}"
            ),
        )

    if expected_media_type and detected != expected_media_type.lower():
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=(
                f"Modality mismatch: file '{filename}' was detected as '{detected}', "
                f"but endpoint '/predict/{expected_media_type}' requires a '{expected_media_type}' file."
            ),
        )

    return detected


def preprocess_media(
    job_id: str,
    media_type: str,
    input_path: Path,
    sample_fps: Optional[float] = None,
) -> Tuple[Dict[str, Any], Dict[str, Any], List[str]]:
    """
    Run modality-specific preprocessing and build the Contract 2.1 `jobContext`.
    """
    workspaces = create_job_workspace(job_id)
    job_dir = workspaces["job_dir"]
    frames_dir = workspaces["frames_dir"]
    audio_target = job_dir / "audio.wav"
    warnings: List[str] = []

    sampled_frames: List[Dict[str, Any]] = []
    fps_int: int = 30
    duration_sec: float = 0.0
    resolution = {"width": 0, "height": 0}
    extracted_frames_dir_str: str | None = None
    extracted_audio_path_str: str | None = None

    if media_type == "video":
        cap = cv2.VideoCapture(str(input_path))
        if not cap.isOpened():
            raise ValueError(f"Could not decode video file: {input_path.name}")

        raw_fps = float(cap.get(cv2.CAP_PROP_FPS) or 0.0)
        if raw_fps <= 0.5 or raw_fps > 240.0 or raw_fps != raw_fps:
            raw_fps = 30.0
        fps_int = max(1, int(round(raw_fps)))

        if sample_fps is not None and sample_fps > 0:
            interval_sec = 1.0 / float(sample_fps)
        else:
            interval_sec = settings.VIDEO_FRAME_INTERVAL_SEC

        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
        step_frames = max(1, int(round(raw_fps * interval_sec)))
        max_frames = max(1, settings.VIDEO_MAX_FRAMES)

        frame_idx = 0
        saved_count = 0
        while saved_count < max_frames:
            ret, frame = cap.read()
            if not ret or frame is None:
                break
            if frame_idx % step_frames == 0:
                if saved_count == 0:
                    h, w = frame.shape[:2]
                    resolution = {"width": int(w), "height": int(h)}
                frame_file = frames_dir / f"frame_{frame_idx:05d}.jpg"
                if cv2_imwrite_unicode(frame_file, frame, ext=".jpg"):
                    time_sec = round(frame_idx / raw_fps, 2)
                    sampled_frames.append(
                        {
                            "frameIndex": frame_idx,
                            "timeSec": time_sec,
                            "path": frame_file.as_posix(),
                        }
                    )
                    saved_count += 1
            frame_idx += 1

        cap.release()

        if not sampled_frames:
            raise ValueError("No valid video frames could be decoded from uploaded video.")

        duration_sec = round(max(total_frames, frame_idx) / raw_fps, 2)
        extracted_frames_dir_str = f"{frames_dir.as_posix()}/"

        # Extract audio track to 16kHz mono wav (gracefully handle silent videos)
        wav_path, audio_warn = extract_or_convert_audio_to_wav(input_path, audio_target)
        if wav_path is not None:
            extracted_audio_path_str = wav_path.as_posix()
        elif audio_warn:
            warnings.append(audio_warn)

    elif media_type == "image":
        img = cv2_imread_unicode(input_path)
        if img is None or img.size == 0:
            raise ValueError(f"Could not decode image file: {input_path.name}")
        h, w = img.shape[:2]
        resolution = {"width": int(w), "height": int(h)}
        fps_int = 1
        frame_file = frames_dir / "frame_00000.jpg"
        cv2_imwrite_unicode(frame_file, img, ext=".jpg")
        sampled_frames.append(
            {
                "frameIndex": 0,
                "timeSec": 0.0,
                "path": frame_file.as_posix(),
            }
        )
        extracted_frames_dir_str = f"{frames_dir.as_posix()}/"
        extracted_audio_path_str = None

    elif media_type == "audio":
        fps_int = 0
        wav_path, audio_warn = extract_or_convert_audio_to_wav(input_path, audio_target)
        if wav_path is None:
            raise ValueError(audio_warn or f"Could not decode audio file: {input_path.name}")
        extracted_audio_path_str = wav_path.as_posix()
        extracted_frames_dir_str = None

    job_context: Dict[str, Any] = {
        "jobId": job_id,
        "mediaType": media_type,
        "extractedFramesDir": extracted_frames_dir_str,
        "extractedAudioPath": extracted_audio_path_str,
        "fps": fps_int,
    }

    internal_meta: Dict[str, Any] = {
        "originalFilePath": input_path.as_posix(),
        "sampledFrames": sampled_frames,
        "durationSec": duration_sec,
        "resolution": resolution,
    }

    return job_context, internal_meta, warnings
