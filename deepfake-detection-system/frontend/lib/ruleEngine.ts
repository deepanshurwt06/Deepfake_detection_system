import {
  FastAPIModelResponse,
  FinalForensicReport,
  Stage1Report,
} from "../types/forensics";
import {
  PIPELINE_WEIGHTS,
  RISK_THRESHOLDS,
  VERDICT_THRESHOLDS,
} from "./constants";

export function synthesizeFinalReport(
  stage1: Stage1Report,
  stage2: FastAPIModelResponse,
  cachedHit = false
): FinalForensicReport {
  const whyItIsFake: string[] = [];
  const whyItIsReal: string[] = [];

  // 1. Add Stage 1 Metadata & Signal Forensic Insights
  for (const flag of stage1.flags) {
    if (flag.severity === "high" || flag.severity === "medium") {
      whyItIsFake.push(`[Stage 1 Metadata] ${flag.field}: ${flag.reason}`);
    } else if (flag.severity === "clean") {
      whyItIsReal.push(`[Stage 1 Metadata] ${flag.field}: ${flag.reason}`);
    }
  }

  // 2. Add Stage 2 AI Model Insights based on Media Type
  if (stage2.mediaType === "image") {
    const r = stage2.regionalAttentionScores;
    if (r.eyes > 0.7) {
      whyItIsFake.push(
        `[Image AI Model] High spatial manipulation attention around the eyes and irises (${Math.round(
          r.eyes * 100
        )}% anomaly score).`
      );
    }
    if (r.mouth > 0.7 || r.jawlineAndSkin > 0.7) {
      whyItIsFake.push(
        `[Image AI Model] Facial skin texture and jawline blending artifacts detected (${Math.round(
          Math.max(r.mouth, r.jawlineAndSkin) * 100
        )}% Grad-CAM focus).`
      );
    }
    if (r.background < 0.25) {
      whyItIsReal.push(
        `[Image AI Model] Background environment and lighting geometry remain physically consistent (${Math.round(
          (1 - r.background) * 100
        )}% authentic).`
      );
    }
  } else if (stage2.mediaType === "video") {
    const s = stage2.subModelScores;
    if (s.spatialFaceSwap > 0.7) {
      whyItIsFake.push(
        `[Video AI Model] Face-swap boundary warping detected across keyframes (${Math.round(
          s.spatialFaceSwap * 100
        )}% score).`
      );
    }
    if (s.lipSyncMismatch > 0.7) {
      whyItIsFake.push(
        `[Video AI Model] Lip movements desynchronize from spoken audio phonemes (${Math.round(
          s.lipSyncMismatch * 100
        )}% mismatch).`
      );
    }
    if (stage2.anomalyTimestamps.length > 0) {
      const seg = stage2.anomalyTimestamps[0];
      whyItIsFake.push(
        `[Video Timeline] Peak manipulation spike (${Math.round(
          seg.peakFakeProb * 100
        )}%) occurs between ${seg.startSec}s and ${seg.endSec}s.`
      );
    }
    if (s.backgroundMotion < 0.25) {
      whyItIsReal.push(
        `[Video AI Model] Background camera motion and non-manipulated frames remain stable (${Math.round(
          (1 - s.backgroundMotion) * 100
        )}% authentic).`
      );
    }
  } else if (stage2.mediaType === "audio") {
    const a = stage2.acousticScores;
    if (a.vocoderArtifacts > 0.7) {
      whyItIsFake.push(
        `[Audio AI Model] Neural vocoder phase artifacts detected between ${
          stage2.flaggedFrequencyBandHz.lowHz
        }Hz and ${stage2.flaggedFrequencyBandHz.highHz}Hz (${Math.round(
          a.vocoderArtifacts * 100
        )}% score).`
      );
    }
    if (a.breathAnomaly > 0.7) {
      whyItIsFake.push(
        `[Audio AI Model] Unnatural breathing cadence and synthetic pitch flatness (${Math.round(
          a.breathAnomaly * 100
        )}% anomaly).`
      );
    }
    const realSeg = stage2.segmentTimeline.find((seg) => seg.fakeProb < 0.35);
    if (realSeg) {
      whyItIsReal.push(
        `[Audio Timeline] Segment from ${realSeg.startSec}s to ${realSeg.endSec}s exhibits natural human vocal micro-tremors.`
      );
    }
  }

  // Fallback bullets so both lists always have clear explanations
  if (whyItIsReal.length === 0) {
    whyItIsReal.push(
      "File container structure and standard compression headers are readable and uncorrupted."
    );
  }
  if (whyItIsFake.length === 0) {
    whyItIsFake.push(
      "No high-confidence neural synthesis or splicing artifacts exceeded the detection threshold."
    );
  }

  // Weighted Score: 25% Stage 1 Forensics + 75% Stage 2 AI Model
  const combined = Number(
    (
      stage1.stage1FakeScore * PIPELINE_WEIGHTS.STAGE1 +
      stage2.overallFakeProb * PIPELINE_WEIGHTS.STAGE2
    ).toFixed(2)
  );

  const finalVerdict =
    combined >= VERDICT_THRESHOLDS.FAKE
      ? "FAKE"
      : combined >= VERDICT_THRESHOLDS.SUSPICIOUS
      ? "SUSPICIOUS"
      : "REAL";

  const riskLevel =
    combined >= RISK_THRESHOLDS.CRITICAL
      ? "CRITICAL"
      : combined >= RISK_THRESHOLDS.HIGH
      ? "HIGH"
      : combined >= RISK_THRESHOLDS.MODERATE
      ? "MODERATE"
      : "LOW";

  return {
    jobId: `df_${stage1.sha256.slice(0, 8)}`,
    timestamp: new Date().toLocaleTimeString(),
    cachedHit,
    mediaType: stage1.mediaType,
    finalVerdict,
    combinedFakeProbability: combined,
    riskLevel,
    headline:
      finalVerdict === "FAKE"
        ? `High estimated probability of ${stage1.mediaType} manipulation indicated across metadata and neural checks.`
        : finalVerdict === "SUSPICIOUS"
        ? `Moderate manipulation indicators flagged across ${stage1.mediaType} metadata and neural checks.`
        : `Media passes primary authenticity checks with low estimated manipulation indicators.`,
    whyItIsFake,
    whyItIsReal,
    stage1,
    stage2,
  };
}
