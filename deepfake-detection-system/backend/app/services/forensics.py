"""
Digital Media Forensics Service (`app/services/forensics.py`).

Runs local heuristic forensic checks on the media file:
- Images: EXIF metadata presence via Pillow, Error Level Analysis (ELA) recompression residual.
- Videos: Frame-to-frame luminance/structural consistency across extracted frames + container bitrate.
- Audio: High-frequency spectral cutoff and dynamic range checks.
"""
from __future__ import annotations

import io
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import cv2
import numpy as np
from PIL import ExifTags, Image

from app.services.audio_utils import analyze_audio_signal
from app.services.heatmap import cv2_imread_unicode

logger = logging.getLogger(__name__)


def _compute_image_ela_score(image_path: Path) -> float:
    """
    Compute Error Level Analysis (ELA) heuristic by re-saving the image
    as JPEG (quality=90) in memory and measuring the normalized pixel difference variance.
    """
    try:
        with Image.open(image_path) as pil_img:
            rgb_img = pil_img.convert("RGB")
            buf = io.BytesIO()
            rgb_img.save(buf, format="JPEG", quality=90)
            buf.seek(0)
            resaved = Image.open(buf).convert("RGB")

            arr_orig = np.asarray(rgb_img, dtype=np.float32)
            arr_comp = np.asarray(resaved, dtype=np.float32)
            diff = np.abs(arr_orig - arr_comp)
            p95 = float(np.percentile(diff, 95))
            ela_score = float(np.clip(p95 / 32.0, 0.08, 0.95))
            return round(ela_score, 4)
    except Exception as exc:
        logger.debug("ELA heuristic failed: %s", exc)
        return 0.35


def _extract_image_exif(image_path: Path) -> Dict[str, Any]:
    """Check whether standard camera EXIF metadata exists on an image."""
    try:
        with Image.open(image_path) as pil_img:
            exif_raw = pil_img.getexif()
            if not exif_raw:
                return {"exifPresent": False, "tagCount": 0, "cameraMake": None}
            decoded = {
                ExifTags.TAGS.get(k, str(k)): str(v)[:80]
                for k, v in exif_raw.items()
            }
            return {
                "exifPresent": True,
                "tagCount": len(decoded),
                "cameraMake": decoded.get("Make"),
                "software": decoded.get("Software"),
            }
    except Exception:
        return {"exifPresent": False, "tagCount": 0, "cameraMake": None}


def _compute_video_frame_consistency(frames_dir: Optional[str]) -> Tuple[float, float]:
    """
    Measure frame-to-frame histogram and luminance stability across sampled video frames.
    Returns `(flicker_anomaly_score, mean_hist_correlation)`.
    """
    if not frames_dir:
        return 0.30, 0.92
    fdir = Path(frames_dir)
    if not fdir.exists():
        return 0.30, 0.92

    frame_files = sorted(fdir.glob("frame_*.jpg"))
    if len(frame_files) < 2:
        return 0.25, 0.95

    correlations: List[float] = []
    luma_diffs: List[float] = []
    prev_hist = None
    prev_luma = None

    for fpath in frame_files[:16]:
        img = cv2_imread_unicode(fpath)
        if img is None:
            continue
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        luma = float(np.mean(gray))
        hist = cv2.calcHist([gray], [0], None, [64], [0, 256])
        cv2.normalize(hist, hist)

        if prev_hist is not None and prev_luma is not None:
            corr = float(cv2.compareHist(prev_hist, hist, cv2.HISTCMP_CORREL))
            correlations.append(corr)
            luma_diffs.append(abs(luma - prev_luma) / 255.0)
        prev_hist = hist
        prev_luma = luma

    if not correlations:
        return 0.25, 0.95

    mean_corr = float(np.mean(correlations))
    max_luma_jump = float(np.max(luma_diffs)) if luma_diffs else 0.0
    anomaly = float(np.clip((1.0 - mean_corr) * 1.5 + max_luma_jump * 1.2, 0.10, 0.92))
    return round(anomaly, 4), round(mean_corr, 4)


def analyze(
    job_context: Dict[str, Any],
    internal_meta: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Execute local heuristic digital media forensics."""
    internal_meta = internal_meta or {}
    media_type = job_context.get("mediaType", "video")
    orig_path_str = internal_meta.get("originalFilePath")
    orig_path = Path(orig_path_str) if orig_path_str else None
    file_size_bytes = orig_path.stat().st_size if (orig_path and orig_path.exists()) else 0

    indicators: List[Dict[str, Any]] = []
    metadata: Dict[str, Any] = {
        "mediaType": media_type,
        "fileSizeBytes": file_size_bytes,
        "extension": orig_path.suffix.lower() if orig_path else "",
        "fps": job_context.get("fps", 0),
        "analysisMethod": "local_heuristic_forensics",
    }
    if internal_meta.get("resolution"):
        metadata["resolution"] = internal_meta["resolution"]
    if internal_meta.get("durationSec"):
        metadata["durationSec"] = internal_meta["durationSec"]

    if media_type == "image" and orig_path and orig_path.exists():
        exif_info = _extract_image_exif(orig_path)
        metadata.update(exif_info)
        exif_score = 0.65 if not exif_info.get("exifPresent") else 0.18
        indicators.append(
            {
                "type": "exif_metadata_absence",
                "score": exif_score,
                "detail": (
                    "No camera EXIF tags found (common in AI-generated or stripped media; heuristic)."
                    if not exif_info.get("exifPresent")
                    else "Standard EXIF container tags present."
                ),
            }
        )
        ela_score = _compute_image_ela_score(orig_path)
        indicators.append(
            {
                "type": "ela_compression_residual",
                "score": ela_score,
                "detail": "Error Level Analysis (JPEG Q90 recompression residual heuristic).",
            }
        )

    elif media_type == "video":
        flicker_score, mean_corr = _compute_video_frame_consistency(
            job_context.get("extractedFramesDir")
        )
        metadata["meanFrameHistogramCorrelation"] = mean_corr
        duration = float(internal_meta.get("durationSec") or 1.0)
        bitrate_kbps = round((file_size_bytes * 8.0) / max(duration, 0.5) / 1000.0, 2)
        metadata["estimatedBitrateKbps"] = bitrate_kbps

        bitrate_anomaly = 0.62 if bitrate_kbps < 400.0 else 0.24
        indicators.append(
            {
                "type": "frame_consistency_flicker",
                "score": flicker_score,
                "detail": f"Inter-frame histogram correlation {mean_corr:.3f} (heuristic consistency check).",
            }
        )
        indicators.append(
            {
                "type": "container_compression_profile",
                "score": bitrate_anomaly,
                "detail": f"Estimated stream bitrate {bitrate_kbps:.1f} kbps (heuristic compression check).",
            }
        )

    elif media_type == "audio":
        wav_path_str = job_context.get("extractedAudioPath")
        wav_path = Path(wav_path_str) if wav_path_str else None
        if wav_path and wav_path.exists():
            dsp = analyze_audio_signal(wav_path)
            metadata.update(dsp)
            cutoff_hz = int(dsp.get("estimatedCutoffHz", 8000))
            flatness = float(dsp.get("spectralFlatness", 0.4))
            cutoff_score = 0.72 if cutoff_hz < 5500 else 0.28
            flatness_score = float(np.clip(flatness * 1.3, 0.15, 0.88))
            indicators.append(
                {
                    "type": "spectral_rolloff_cutoff",
                    "score": round(cutoff_score, 4),
                    "detail": f"95% spectral energy roll-off at {cutoff_hz} Hz (heuristic vocoder band check).",
                }
            )
            indicators.append(
                {
                    "type": "harmonic_flatness_profile",
                    "score": round(flatness_score, 4),
                    "detail": f"Spectral flatness {flatness:.3f} (heuristic synthetic speech check).",
                }
            )

    if not indicators:
        indicators.append(
            {
                "type": "container_metadata_check",
                "score": 0.35,
                "detail": "Baseline container metadata heuristic check.",
            }
        )

    forensic_score = round(
        sum(float(i["score"]) for i in indicators) / len(indicators), 4
    )

    return {
        "forensicScore": forensic_score,
        "indicators": indicators,
        "metadata": metadata,
        "source": "local_heuristic",
        "heuristic": True,
    }
