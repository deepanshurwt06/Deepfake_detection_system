"""
Multimodal Fusion & Risk Scoring Engine for DeepShield.

Implements the weighted linear fusion formula:
    Final = Wv*Sv + Wi*Si + Wa*Sa + Wf*Sf + Wx*Sx
Only modalities that are actually present in the current job are included, and their
configured weights are renormalized to sum to 1.0.

Outputs:
- `finalScore`: float in [0.0, 1.0]
- `riskScore`: integer in [0, 100]
- `verdict`: "Deepfake" (riskScore >= 50) or "Real" (riskScore < 50)
- `riskLevel`: "Low" (<30), "Medium" (30-49), or "High" (>=50)
- `confidence`: float in [0.5, 0.99] reflecting inter-module agreement and distance from threshold
- `weightsUsed`, `rawWeights`, `componentScores`, `modalitiesPresent` for full transparency.
"""
from __future__ import annotations

from typing import Any, Dict, List

import numpy as np

from app.config import settings


def compute_fusion_score(
    model_outputs: Dict[str, Any],
    forensics_output: Dict[str, Any],
    xai_output: Dict[str, Any],
) -> Dict[str, Any]:
    """
    Fuse available modality detector scores with forensics and XAI scores into
    a unified risk assessment.
    """
    raw_weights: Dict[str, float] = {
        "video": float(settings.WEIGHT_VIDEO),
        "image": float(settings.WEIGHT_IMAGE),
        "audio": float(settings.WEIGHT_AUDIO),
        "forensics": float(settings.WEIGHT_FORENSICS),
        "xai": float(settings.WEIGHT_XAI),
    }

    component_scores: Dict[str, float] = {}

    if "video" in model_outputs and isinstance(model_outputs["video"], dict):
        component_scores["video"] = float(model_outputs["video"].get("overallFakeProb", 0.0))

    if "image" in model_outputs and isinstance(model_outputs["image"], dict):
        component_scores["image"] = float(model_outputs["image"].get("overallFakeProb", 0.0))

    if "audio" in model_outputs and isinstance(model_outputs["audio"], dict):
        component_scores["audio"] = float(model_outputs["audio"].get("overallFakeProb", 0.0))

    if forensics_output and "forensicScore" in forensics_output:
        component_scores["forensics"] = float(forensics_output["forensicScore"])

    if xai_output and "xaiScore" in xai_output:
        component_scores["xai"] = float(xai_output["xaiScore"])

    modalities_present: List[str] = list(component_scores.keys())
    active_raw_sum = sum(raw_weights.get(k, 0.0) for k in modalities_present)

    weights_used: Dict[str, float] = {}
    if active_raw_sum > 0:
        for k in modalities_present:
            weights_used[k] = round(raw_weights.get(k, 0.0) / active_raw_sum, 4)
    elif modalities_present:
        uniform = round(1.0 / len(modalities_present), 4)
        for k in modalities_present:
            weights_used[k] = uniform

    final_score = sum(
        weights_used[k] * component_scores[k] for k in modalities_present
    )
    final_score = float(np.clip(final_score, 0.0, 1.0))
    risk_score = int(round(final_score * 100))
    risk_score = max(0, min(100, risk_score))

    verdict = "Deepfake" if risk_score >= 50 else "Real"
    if risk_score < 30:
        risk_level = "Low"
    elif risk_score < 50:
        risk_level = "Medium"
    else:
        risk_level = "High"

    # Compute confidence based on margin from decision boundary (0.5) and inter-signal agreement
    margin_confidence = abs(final_score - 0.5) * 2.0  # 0.0 at boundary, 1.0 at extremes
    vals = list(component_scores.values())
    std_dev = float(np.std(vals)) if len(vals) > 1 else 0.0
    agreement = max(0.0, 1.0 - std_dev * 1.5)
    confidence = float(np.clip(0.55 + 0.30 * margin_confidence + 0.14 * agreement, 0.50, 0.99))

    return {
        "finalScore": round(final_score, 4),
        "riskScore": risk_score,
        "verdict": verdict,
        "riskLevel": risk_level,
        "confidence": round(confidence, 4),
        "weightsUsed": weights_used,
        "rawWeights": raw_weights,
        "componentScores": {k: round(v, 4) for k, v in component_scores.items()},
        "modalitiesPresent": modalities_present,
    }
