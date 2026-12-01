"""
Deterministic Mock Detector for DeepShield (`DETECTOR_BACKEND=mock`).

Produces realistic, deterministic outputs matching Contracts 2.3, 2.4, and 2.5:
- Seeded by the SHA-256 digest of the input media file so identical files always
  yield identical scores.
- Supports `FORCE_VERDICT=FAKE` or `FORCE_VERDICT=REAL` environment variable override
  for predictable frontend and classroom demos.
- Performs real OpenCV Haar cascade face detection, generates real blended Grad-CAM
  heatmap overlays on decoded frames, and builds real STFT spectrograms from audio.
- Always sets `"simulated": True` so simulated outputs are never mistaken for trained
  deep learning model predictions.
"""
from __future__ import annotations

import hashlib
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np

from app.config import settings
from app.detectors.base import BaseDetector
from app.services.audio_utils import analyze_audio_signal, generate_spectrogram_base64
from app.services.heatmap import (
    cv2_imread_unicode,
    detect_face_bbox,
    encode_bgr_to_base64,
    generate_gradcam_overlay,
)


def _compute_file_seed(file_path: Optional[Path], fallback_str: str = "deepshield") -> int:
    """Compute a deterministic 32-bit integer seed from the file's SHA-256 hash."""
    h = hashlib.sha256()
    if file_path and file_path.exists() and file_path.is_file():
        with file_path.open("rb") as f:
            while True:
                chunk = f.read(65536)
                if not chunk:
                    break
                h.update(chunk)
    else:
        h.update(fallback_str.encode("utf-8"))
    return int.from_bytes(h.digest()[:4], "big")


def _resolve_base_fake_prob(rng: np.random.Generator) -> float:
    """Determine baseline fake probability respecting FORCE_VERDICT if set."""
    forced = settings.FORCE_VERDICT.strip().upper()
    if forced == "FAKE":
        return float(rng.uniform(0.82, 0.96))
    if forced == "REAL":
        return float(rng.uniform(0.08, 0.26))
    # Deterministic bimodal distribution so test files clearly land in FAKE or REAL
    if rng.random() >= 0.45:
        return float(rng.uniform(0.74, 0.95))
    return float(rng.uniform(0.10, 0.32))


class MockDetector(BaseDetector):
    """
    Deterministic simulation detector that executes real OpenCV/DSP image & audio
    routines and returns exact Contract 2.3, 2.4, and 2.5 schemas with `"simulated": True`.
    """

    def predict(self, ctx: Dict[str, Any]) -> Dict[str, Any]:
        media_type = str(ctx.get("mediaType", "video")).lower()
        if media_type == "image":
            return self._predict_image(ctx)
        if media_type == "video":
            return self._predict_video(ctx)
        if media_type == "audio":
            return self._predict_audio(ctx)
        raise ValueError(f"Unsupported mediaType for detector: {media_type}")

    def _predict_image(self, ctx: Dict[str, Any]) -> Dict[str, Any]:
        """Produce Contract 2.3 IMAGE model response."""
        t0 = time.perf_counter()
        orig_path_str = ctx.get("originalFilePath")
        orig_path = Path(orig_path_str) if orig_path_str else None
        seed = _compute_file_seed(orig_path, fallback_str=str(ctx.get("jobId", "img")))
        rng = np.random.default_rng(seed)

        # Load image from extractedFramesDir or originalFilePath
        img_bgr = None
        frames_dir = ctx.get("extractedFramesDir")
        if frames_dir:
            candidates = sorted(Path(frames_dir).glob("frame_*.jpg"))
            if candidates:
                img_bgr = cv2_imread_unicode(candidates[0])
        if img_bgr is None and orig_path and orig_path.exists():
            img_bgr = cv2_imread_unicode(orig_path)
        if img_bgr is None:
            img_bgr = np.full((256, 256, 3), 128, dtype=np.uint8)

        face_detected, bbox = detect_face_bbox(img_bgr)
        overall_prob = round(_resolve_base_fake_prob(rng), 2)
        verdict = "FAKE" if overall_prob >= 0.5 else "REAL"

        overlay_bgr = generate_gradcam_overlay(
            img_bgr=img_bgr,
            bbox=bbox,
            seed_int=seed,
            fake_prob=overall_prob,
        )
        gradcam_b64 = encode_bgr_to_base64(overlay_bgr, ext=".png")

        def _jitter(base: float, low: float = 0.05, high: float = 0.99) -> float:
            return round(float(np.clip(base + rng.uniform(-0.08, 0.08), low, high)), 2)

        elapsed_ms = max(45, int((time.perf_counter() - t0) * 1000))
        return {
            "status": "success",
            "mediaType": "image",
            "modelName": "ViT-Deepfake-Image-v1",
            "inferenceTimeMs": elapsed_ms,
            "faceDetected": bool(face_detected),
            "overallFakeProb": overall_prob,
            "verdict": verdict,
            "faceBoundingBox": bbox,
            "regionalAttentionScores": {
                "eyes": _jitter(overall_prob),
                "mouth": _jitter(overall_prob * 0.94),
                "nose": _jitter(overall_prob * 0.48),
                "jawlineAndSkin": _jitter(overall_prob * 0.96),
                "background": round(float(rng.uniform(0.04, 0.14)), 2),
            },
            "gradcamBase64": gradcam_b64,
            "simulated": True,
        }

    def _predict_video(self, ctx: Dict[str, Any]) -> Dict[str, Any]:
        """Produce Contract 2.4 VIDEO model response."""
        t0 = time.perf_counter()
        orig_path_str = ctx.get("originalFilePath")
        orig_path = Path(orig_path_str) if orig_path_str else None
        seed = _compute_file_seed(orig_path, fallback_str=str(ctx.get("jobId", "vid")))
        rng = np.random.default_rng(seed)

        overall_prob = round(_resolve_base_fake_prob(rng), 2)
        verdict = "FAKE" if overall_prob >= 0.5 else "REAL"

        frames_dir = ctx.get("extractedFramesDir")
        sampled_frames: List[Dict[str, Any]] = list(ctx.get("sampledFrames", []))
        if not sampled_frames and frames_dir and Path(frames_dir).exists():
            fps = max(1, int(ctx.get("fps", 30)))
            for idx, fpath in enumerate(sorted(Path(frames_dir).glob("frame_*.jpg"))):
                sampled_frames.append(
                    {
                        "frameIndex": idx * fps,
                        "timeSec": round(float(idx), 2),
                        "path": fpath.as_posix(),
                    }
                )

        if not sampled_frames:
            sampled_frames = [
                {"frameIndex": 0, "timeSec": 0.0, "path": ""},
                {"frameIndex": 30, "timeSec": 1.0, "path": ""},
                {"frameIndex": 60, "timeSec": 2.0, "path": ""},
            ]

        frame_timeline: List[Dict[str, Any]] = []
        worst_entry = sampled_frames[0]
        worst_prob = -1.0

        n_frames = len(sampled_frames)
        for i, fmeta in enumerate(sampled_frames):
            # Create a realistic temporal anomaly curve peaking in middle frames
            mid_boost = 1.0 if (n_frames <= 2 or (0.25 <= i / max(1, n_frames - 1) <= 0.75)) else 0.35
            raw_p = overall_prob * mid_boost + float(rng.uniform(-0.06, 0.06))
            f_prob = round(float(np.clip(raw_p, 0.05, 0.99)), 2)
            item = {
                "timeSec": float(fmeta.get("timeSec", float(i))),
                "frameIndex": int(fmeta.get("frameIndex", i * 30)),
                "fakeProb": f_prob,
            }
            frame_timeline.append(item)
            if f_prob > worst_prob:
                worst_prob = f_prob
                worst_entry = {**fmeta, "fakeProb": f_prob}

        # Load worst frame to run face detection and generate Grad-CAM overlay
        worst_img = None
        if worst_entry.get("path") and Path(worst_entry["path"]).exists():
            worst_img = cv2_imread_unicode(Path(worst_entry["path"]))
        if worst_img is None:
            worst_img = np.full((240, 320, 3), 120, dtype=np.uint8)

        face_detected, bbox = detect_face_bbox(worst_img)
        overlay_bgr = generate_gradcam_overlay(
            img_bgr=worst_img,
            bbox=bbox,
            seed_int=seed,
            fake_prob=max(overall_prob, worst_prob),
        )
        orig_frame_b64 = encode_bgr_to_base64(worst_img, ext=".jpg")
        gradcam_overlay_b64 = encode_bgr_to_base64(overlay_bgr, ext=".png")

        def _sub_score(mult: float) -> float:
            return round(float(np.clip(overall_prob * mult + rng.uniform(-0.05, 0.05), 0.05, 0.99)), 2)

        sub_scores = {
            "spatialFaceSwap": _sub_score(1.02),
            "temporalFlicker": _sub_score(0.93),
            "lipSyncMismatch": _sub_score(0.98),
            "eyeBlinkAnomaly": _sub_score(0.86),
            "backgroundMotion": round(float(rng.uniform(0.04, 0.12)), 2),
        }

        dominant_artifact = max(
            ("spatialFaceSwap", "temporalFlicker", "lipSyncMismatch", "eyeBlinkAnomaly"),
            key=lambda k: sub_scores[k],
        )

        # Build anomalyTimestamps windows
        high_frames = [f for f in frame_timeline if f["fakeProb"] >= 0.50]
        anomaly_timestamps: List[Dict[str, Any]] = []
        if high_frames:
            start_s = float(high_frames[0]["timeSec"])
            end_s = max(start_s + 1.0, float(high_frames[-1]["timeSec"]))
            peak_p = max(float(f["fakeProb"]) for f in high_frames)
            anomaly_timestamps.append(
                {
                    "startSec": round(start_s, 2),
                    "endSec": round(end_s, 2),
                    "peakFakeProb": round(peak_p, 2),
                    "dominantArtifact": dominant_artifact,
                }
            )
        elif overall_prob >= 0.50:
            anomaly_timestamps.append(
                {
                    "startSec": 0.0,
                    "endSec": round(float(frame_timeline[-1]["timeSec"]) or 1.0, 2),
                    "peakFakeProb": overall_prob,
                    "dominantArtifact": dominant_artifact,
                }
            )

        elapsed_ms = max(120, int((time.perf_counter() - t0) * 1000))
        return {
            "status": "success",
            "mediaType": "video",
            "modelName": "TimeSformer-LipSync-v1",
            "inferenceTimeMs": elapsed_ms,
            "faceDetected": bool(face_detected),
            "overallFakeProb": overall_prob,
            "verdict": verdict,
            "subModelScores": sub_scores,
            "frameTimeline": frame_timeline,
            "anomalyTimestamps": anomaly_timestamps,
            "worstFrameGradcam": {
                "timeSec": float(worst_entry.get("timeSec", 0.0)),
                "frameIndex": int(worst_entry.get("frameIndex", 0)),
                "originalFrameBase64": orig_frame_b64,
                "gradcamOverlayBase64": gradcam_overlay_b64,
            },
            "simulated": True,
        }

    def _predict_audio(self, ctx: Dict[str, Any]) -> Dict[str, Any]:
        """Produce Contract 2.5 AUDIO model response."""
        t0 = time.perf_counter()
        audio_path_str = ctx.get("extractedAudioPath") or ctx.get("originalFilePath")
        audio_path = Path(audio_path_str) if audio_path_str else None
        seed = _compute_file_seed(audio_path, fallback_str=str(ctx.get("jobId", "aud")))
        rng = np.random.default_rng(seed)

        overall_prob = round(_resolve_base_fake_prob(rng), 2)
        verdict = "FAKE" if overall_prob >= 0.5 else "REAL"

        dsp_info = analyze_audio_signal(audio_path) if (audio_path and audio_path.exists()) else {}
        duration_sec = max(1.0, float(dsp_info.get("durationSec") or 3.0))

        # Construct segment timeline across audio duration
        n_segs = 3
        seg_len = round(duration_sec / n_segs, 2)
        segment_timeline: List[Dict[str, Any]] = []
        for idx in range(n_segs):
            s_start = round(idx * seg_len, 2)
            s_end = round(duration_sec if idx == n_segs - 1 else (idx + 1) * seg_len, 2)
            factor = 1.02 if idx >= 1 else 0.45
            seg_prob = round(float(np.clip(overall_prob * factor + rng.uniform(-0.05, 0.05), 0.05, 0.99)), 2)
            segment_timeline.append(
                {
                    "startSec": s_start,
                    "endSec": max(round(s_start + 0.5, 2), s_end),
                    "fakeProb": seg_prob,
                }
            )

        spec_b64 = generate_spectrogram_base64(audio_path, seed_int=seed)

        def _ac_score(mult: float) -> float:
            return round(float(np.clip(overall_prob * mult + rng.uniform(-0.05, 0.05), 0.05, 0.99)), 2)

        elapsed_ms = max(60, int((time.perf_counter() - t0) * 1000))
        return {
            "status": "success",
            "mediaType": "audio",
            "modelName": "Wav2Vec2-RawNet2-Spoof",
            "inferenceTimeMs": elapsed_ms,
            "overallFakeProb": overall_prob,
            "verdict": verdict,
            "acousticScores": {
                "vocoderArtifacts": _ac_score(1.03),
                "pitchFlatness": _ac_score(0.92),
                "breathAnomaly": _ac_score(0.96),
                "backgroundNoiseConsistency": round(float(rng.uniform(0.08, 0.22)), 2),
            },
            "flaggedFrequencyBandHz": {
                "lowHz": 4200,
                "highHz": 11000,
            },
            "segmentTimeline": segment_timeline,
            "spectrogramBase64": spec_b64,
            "simulated": True,
        }
