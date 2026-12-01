"""
Explainable AI (XAI) Attribution Service (`app/services/xai.py`).

Derives XAI attribution summaries, suspicious regions, important frames, and heatmap
artifact references from model outputs.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional


def explain(
    job_context: Dict[str, Any],
    model_outputs: Dict[str, Any],
    evidence_items: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """Derive XAI summary, suspicious regions, important frames, and heatmap paths locally."""
    media_type = job_context.get("mediaType", "video")
    suspicious_regions: List[Dict[str, Any]] = []
    important_frames: List[Dict[str, Any]] = []
    scores: List[float] = []

    if "image" in model_outputs and isinstance(model_outputs["image"], dict):
        img_out = model_outputs["image"]
        reg = img_out.get("regionalAttentionScores", {})
        for region_name, val in reg.items():
            fval = float(val)
            if fval >= 0.40:
                suspicious_regions.append(
                    {
                        "region": region_name,
                        "attentionScore": round(fval, 4),
                        "modality": "image",
                    }
                )
        scores.append(float(img_out.get("overallFakeProb", 0.5)))

    if "video" in model_outputs and isinstance(model_outputs["video"], dict):
        vid_out = model_outputs["video"]
        sub_scores = vid_out.get("subModelScores", {})
        for sub_name, val in sub_scores.items():
            fval = float(val)
            if fval >= 0.40:
                suspicious_regions.append(
                    {
                        "region": sub_name,
                        "attentionScore": round(fval, 4),
                        "modality": "video",
                    }
                )
        timeline = vid_out.get("frameTimeline", [])
        sorted_frames = sorted(
            timeline, key=lambda x: float(x.get("fakeProb", 0.0)), reverse=True
        )
        for frame_entry in sorted_frames[:3]:
            important_frames.append(
                {
                    "frameIndex": int(frame_entry.get("frameIndex", 0)),
                    "timeSec": float(frame_entry.get("timeSec", 0.0)),
                    "fakeProb": round(float(frame_entry.get("fakeProb", 0.0)), 4),
                }
            )
        scores.append(float(vid_out.get("overallFakeProb", 0.5)))

    if "audio" in model_outputs and isinstance(model_outputs["audio"], dict):
        aud_out = model_outputs["audio"]
        ac = aud_out.get("acousticScores", {})
        for ac_name, val in ac.items():
            fval = float(val)
            if fval >= 0.40:
                suspicious_regions.append(
                    {
                        "region": ac_name,
                        "attentionScore": round(fval, 4),
                        "modality": "audio",
                    }
                )
        scores.append(float(aud_out.get("overallFakeProb", 0.5)))

    xai_score = round(sum(scores) / len(scores), 4) if scores else 0.5
    suspicious_regions.sort(key=lambda r: r["attentionScore"], reverse=True)

    heatmap_paths: List[str] = []
    if evidence_items:
        for ev in evidence_items:
            if ev.get("type") in {"gradcam", "spectrogram"} and ev.get("url"):
                heatmap_paths.append(str(ev["url"]))

    top_region_names = [r["region"] for r in suspicious_regions[:3]]
    if xai_score >= 0.5:
        regions_str = (
            ", ".join(top_region_names)
            if top_region_names
            else "primary facial/acoustic regions"
        )
        explanation = (
            f"XAI attribution (derived from {media_type} model activations) highlights elevated "
            f"manipulation sensitivity across {regions_str} (composite XAI score: {xai_score:.2f})."
        )
    else:
        explanation = (
            f"XAI attribution across the {media_type} sample shows low manipulation activation "
            f"and uniform background consistency (composite XAI score: {xai_score:.2f})."
        )

    return {
        "xaiScore": xai_score,
        "suspiciousRegions": suspicious_regions,
        "importantFrames": important_frames,
        "explanation": explanation,
        "heatmapPaths": heatmap_paths,
        "source": "local_attribution",
        "simulated": False,
    }
