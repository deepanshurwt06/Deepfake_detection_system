"""
Analysis Pipeline Orchestrator (`app/services/pipeline.py`).

Supports BOTH:
1. Synchronous Stage 2 inference (`run_sync_stage2_prediction`) used by the VERITAS
   Next.js frontend via `POST /predict/{mediaType}` and `POST /predict` — returns
   Contract 2.3 (image), 2.4 (video), or 2.5 (audio) with inline base64 visualizations
   while also recording the completed job in SQLite for `/history` and PDF reports.
2. Asynchronous job execution (`execute_analysis_pipeline`) used by `/analysis/upload`.
"""
from __future__ import annotations

import logging
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

from app.config import settings
from app.database import (
    complete_job,
    create_or_replace_job,
    get_job,
    update_job_progress,
)
from app.detectors import get_detector
from app.services import forensics, fusion, media, storage, xai

logger = logging.getLogger(__name__)


def build_detailed_models(
    job_id: str,
    model_outputs: Dict[str, Any],
    gradcam_disk_path: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Mapper that produces Contract 2.2 (`detailedModels`) from the per-modality
    model outputs (2.4 Video, 2.5 Audio, 2.3 Image).
    """
    total_inference_ms = 0
    visual_spatial: Optional[Dict[str, Any]] = None
    video_temporal: Optional[Dict[str, Any]] = None
    audio_spoof: Optional[Dict[str, Any]] = None

    vid = model_outputs.get("video")
    img = model_outputs.get("image")
    aud = model_outputs.get("audio")

    if isinstance(vid, dict):
        total_inference_ms += int(vid.get("inferenceTimeMs", 0))
        sub = vid.get("subModelScores", {})
        spatial_prob = float(sub.get("spatialFaceSwap", vid.get("overallFakeProb", 0.5)))
        lip_score = float(sub.get("lipSyncMismatch", 0.5))
        blink_score = float(sub.get("eyeBlinkAnomaly", 0.5))
        bg_score = float(sub.get("backgroundMotion", 0.08))
        worst_frame = vid.get("worstFrameGradcam", {})
        worst_idx = int(worst_frame.get("frameIndex", 0))

        overlay_path = (
            gradcam_disk_path or f"/shared_storage/{job_id}/gradcam_frame_{worst_idx}.png"
        )

        visual_spatial = {
            "modelName": "EfficientNet-B4-FaceForensics",
            "fakeProbability": round(spatial_prob, 2),
            "gradcamOverlayPath": overlay_path,
            "regionalAttention": {
                "mouth": round(lip_score, 2),
                "eyes": round(blink_score, 2),
                "jawline": round(min(0.99, (spatial_prob + lip_score) / 2.0), 2),
                "background": round(bg_score, 2),
            },
        }

        frame_probs = [
            {
                "frame": int(item.get("frameIndex", 0)),
                "timeSec": float(item.get("timeSec", 0.0)),
                "fakeProb": round(float(item.get("fakeProb", 0.0)), 2),
            }
            for item in vid.get("frameTimeline", [])
        ]
        video_temporal = {
            "modelName": "TimeSformer-LipSync",
            "lipSyncMismatchScore": round(lip_score, 2),
            "blinkIrregularityScore": round(blink_score, 2),
            "frameProbabilities": frame_probs,
        }

    elif isinstance(img, dict):
        total_inference_ms += int(img.get("inferenceTimeMs", 0))
        reg = img.get("regionalAttentionScores", {})
        visual_spatial = {
            "modelName": img.get("modelName", "EfficientNet-B4-FaceForensics"),
            "fakeProbability": round(float(img.get("overallFakeProb", 0.5)), 2),
            "gradcamOverlayPath": (
                gradcam_disk_path or f"/shared_storage/{job_id}/evidence/image_gradcam.png"
            ),
            "regionalAttention": {
                "mouth": round(float(reg.get("mouth", 0.5)), 2),
                "eyes": round(float(reg.get("eyes", 0.5)), 2),
                "jawline": round(float(reg.get("jawlineAndSkin", 0.5)), 2),
                "background": round(float(reg.get("background", 0.08)), 2),
            },
        }

    if isinstance(aud, dict):
        total_inference_ms += int(aud.get("inferenceTimeMs", 0))
        ac = aud.get("acousticScores", {})
        freq_band = aud.get("flaggedFrequencyBandHz", {})
        low_hz = int(freq_band.get("lowHz", 3800))
        high_hz = int(freq_band.get("highHz", 7600))
        breath_anomaly = float(ac.get("breathAnomaly", 0.80))
        audio_spoof = {
            "modelName": "Wav2Vec2-RawNet2",
            "voiceCloneProbability": round(float(aud.get("overallFakeProb", 0.5)), 2),
            "vocoderArtifactScore": round(float(ac.get("vocoderArtifacts", 0.5)), 2),
            "naturalBreathScore": round(max(0.01, 1.0 - breath_anomaly), 2),
            "flaggedFrequencyHz": [low_hz, high_hz],
        }

    return {
        "jobId": job_id,
        "inferenceTimeMs": total_inference_ms,
        "models": {
            "visualSpatial": visual_spatial,
            "videoTemporal": video_temporal,
            "audioSpoof": audio_spoof,
        },
    }


def _build_human_summary(
    media_type: str,
    fusion_res: Dict[str, Any],
    simulated: bool,
) -> str:
    """Create a concise human-readable executive summary for the analysis result."""
    verdict = fusion_res["verdict"]
    risk = fusion_res["riskScore"]
    level = fusion_res["riskLevel"]
    conf = int(round(fusion_res["confidence"] * 100))
    sim_tag = " [SIMULATED DETECTOR]" if simulated else ""
    modalities = ", ".join(fusion_res.get("modalitiesPresent", [media_type]))
    return (
        f"{verdict} detected ({level} risk: {risk}/100, {conf}% confidence) across "
        f"analyzed {media_type} modalities ({modalities}){sim_tag}."
    )


def run_sync_stage2_prediction(
    job_id: str,
    media_type: str,
    original_filename: str,
    input_path: Path,
    sample_fps: Optional[float] = None,
) -> Dict[str, Any]:
    """
    Execute synchronous Stage 2 preprocessing + model inference for `POST /predict/{mediaType}`.
    Returns the exact Contract 2.3 / 2.4 / 2.5 JSON expected by the VERITAS frontend
    (including inline `data:image/...;base64,...` overlays/spectrograms) and records
    the full forensic job in SQLite.
    """
    t_start = time.perf_counter()
    timings: Dict[str, int] = {}

    workspaces = storage.create_job_workspace(job_id)
    create_or_replace_job(
        job_id=job_id,
        media_type=media_type,
        original_filename=original_filename,
        file_path=input_path.as_posix(),
        job_dir=workspaces["job_dir"].as_posix(),
        simulated=(settings.DETECTOR_BACKEND != "torch"),
        status="processing",
        stage="preprocessing",
        progress=20,
    )

    # 1. Preprocess media
    t0 = time.perf_counter()
    job_context, internal_meta, warnings = media.preprocess_media(
        job_id=job_id,
        media_type=media_type,
        input_path=input_path,
        sample_fps=sample_fps,
    )
    timings["preprocessingMs"] = int((time.perf_counter() - t0) * 1000)

    # 2. Run Detector (TorchDetector or MockDetector)
    t0 = time.perf_counter()
    update_job_progress(job_id, status="processing", stage="detecting", progress=55)
    detector = get_detector()
    primary_model_out = detector.predict({**job_context, **internal_meta, "mediaType": media_type})
    is_simulated = bool(primary_model_out.get("simulated", True))

    raw_model_outputs: Dict[str, Any] = {media_type: primary_model_out}
    anomaly_timestamps: List[Dict[str, Any]] = []
    if media_type == "video":
        anomaly_timestamps = list(primary_model_out.get("anomalyTimestamps", []))

    # Save evidence files to disk for history/PDF report while keeping inline base64 in `primary_model_out`
    sanitized_model_outputs, evidence_items = storage.extract_and_save_evidence(
        job_id, raw_model_outputs
    )
    timings["detectingMs"] = int((time.perf_counter() - t0) * 1000)

    gradcam_disk_path = None
    for ev in evidence_items:
        if ev.get("type") == "gradcam":
            gradcam_disk_path = ev.get("url")
            break
    detailed_models = build_detailed_models(
        job_id=job_id,
        model_outputs=sanitized_model_outputs,
        gradcam_disk_path=gradcam_disk_path,
    )

    # 3. Explainable AI & Forensics & Fusion for persisted job record
    t0 = time.perf_counter()
    xai_result = xai.explain(
        job_context=job_context,
        model_outputs=sanitized_model_outputs,
        evidence_items=evidence_items,
    )
    timings["explainingMs"] = int((time.perf_counter() - t0) * 1000)

    t0 = time.perf_counter()
    forensics_result = forensics.analyze(
        job_context=job_context,
        internal_meta=internal_meta,
    )
    timings["forensicsMs"] = int((time.perf_counter() - t0) * 1000)

    t0 = time.perf_counter()
    fusion_result = fusion.compute_fusion_score(
        model_outputs=sanitized_model_outputs,
        forensics_output=forensics_result,
        xai_output=xai_result,
    )
    timings["fusingMs"] = int((time.perf_counter() - t0) * 1000)
    timings["totalMs"] = int((time.perf_counter() - t_start) * 1000)

    report_url = f"{settings.API_V1_PREFIX}/analysis/{job_id}/report"
    summary_text = _build_human_summary(
        media_type=media_type,
        fusion_res=fusion_result,
        simulated=is_simulated,
    )

    final_result_json: Dict[str, Any] = {
        "jobId": job_id,
        "status": "completed",
        "mediaType": media_type,
        "filename": original_filename,
        "verdict": fusion_result["verdict"],
        "riskScore": fusion_result["riskScore"],
        "riskLevel": fusion_result["riskLevel"],
        "confidence": fusion_result["confidence"],
        "summary": summary_text,
        "modelOutputs": sanitized_model_outputs,
        "detailedModels": detailed_models,
        "jobContext": job_context,
        "xai": xai_result,
        "forensics": forensics_result,
        "fusion": fusion_result,
        "anomalyTimestamps": anomaly_timestamps,
        "evidence": evidence_items,
        "reportUrl": report_url,
        "warnings": warnings,
        "timings": timings,
        "simulated": is_simulated,
    }

    complete_job(
        job_id=job_id,
        verdict=fusion_result["verdict"],
        risk_score=float(fusion_result["riskScore"]),
        risk_level=fusion_result["riskLevel"],
        confidence=float(fusion_result["confidence"]),
        simulated=is_simulated,
        result_json=final_result_json,
        stage2_json=primary_model_out,
    )

    return primary_model_out


def execute_analysis_pipeline(job_id: str) -> None:
    """
    Run the full analysis pipeline for an asynchronously uploaded `job_id`.
    """
    job = get_job(job_id)
    if job is None:
        logger.error("AnalysisJob %s not found in database.", job_id)
        return

    try:
        run_sync_stage2_prediction(
            job_id=job["job_id"],
            media_type=job["media_type"],
            original_filename=job["original_filename"],
            input_path=Path(job["file_path"]),
        )
    except Exception as exc:
        logger.exception("Analysis pipeline failed for job %s: %s", job_id, exc)
        update_job_progress(
            job_id=job_id,
            status="failed",
            stage="failed",
            progress=int(job.get("progress") or 0),
            error_message=str(exc),
        )
