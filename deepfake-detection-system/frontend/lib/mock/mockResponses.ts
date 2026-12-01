import {
  FastAPIAudioResponse,
  FastAPIImageResponse,
  FastAPIModelResponse,
  FastAPIVideoResponse,
  Stage1Report,
} from "../../types/forensics";

export function generateMockFastAPIResponse(
  stage1: Stage1Report
): FastAPIModelResponse {
  if (stage1.mediaType === "image") {
    const res: FastAPIImageResponse = {
      status: "success",
      mediaType: "image",
      modelName: "ViT-Deepfake-Image-v1 (Mock FastAPI)",
      inferenceTimeMs: 410,
      faceDetected: true,
      overallFakeProb: 0.93,
      verdict: "FAKE",
      faceBoundingBox: { x: 140, y: 95, width: 320, height: 360 },
      regionalAttentionScores: {
        eyes: 0.95,
        mouth: 0.88,
        nose: 0.44,
        jawlineAndSkin: 0.91,
        background: 0.11,
      },
      gradcamBase64: stage1.elaHeatmapDataUrl || "",
    };
    return res;
  }

  if (stage1.mediaType === "video") {
    const res: FastAPIVideoResponse = {
      status: "success",
      mediaType: "video",
      modelName: "TimeSformer-LipSync-v1 (Mock FastAPI)",
      inferenceTimeMs: 2450,
      faceDetected: true,
      overallFakeProb: 0.91,
      verdict: "FAKE",
      subModelScores: {
        spatialFaceSwap: 0.94,
        temporalFlicker: 0.84,
        lipSyncMismatch: 0.89,
        eyeBlinkAnomaly: 0.77,
        backgroundMotion: 0.08,
      },
      frameTimeline: [
        { timeSec: 0, frameIndex: 0, fakeProb: 0.14 },
        { timeSec: 1, frameIndex: 30, fakeProb: 0.18 },
        { timeSec: 2, frameIndex: 60, fakeProb: 0.91 },
        { timeSec: 3, frameIndex: 90, fakeProb: 0.96 },
        { timeSec: 4, frameIndex: 120, fakeProb: 0.89 },
        { timeSec: 5, frameIndex: 150, fakeProb: 0.19 },
        { timeSec: 6, frameIndex: 180, fakeProb: 0.12 },
      ],
      anomalyTimestamps: [
        {
          startSec: 2.0,
          endSec: 4.5,
          peakFakeProb: 0.96,
          dominantArtifact: "Lip-Sync & Jawline Boundary Warping",
        },
      ],
      worstFrameGradcam: {
        timeSec: 3.0,
        frameIndex: 90,
        originalFrameBase64: "",
        gradcamOverlayBase64: "",
      },
    };
    return res;
  }

  const res: FastAPIAudioResponse = {
    status: "success",
    mediaType: "audio",
    modelName: "Wav2Vec2-RawNet2-Spoof (Mock FastAPI)",
    inferenceTimeMs: 780,
    overallFakeProb: 0.88,
    verdict: "FAKE",
    acousticScores: {
      vocoderArtifacts: 0.92,
      pitchFlatness: 0.81,
      breathAnomaly: 0.86,
      backgroundNoiseConsistency: 0.15,
    },
    flaggedFrequencyBandHz: { lowHz: 4000, highHz: 11025 },
    segmentTimeline: [
      { startSec: 0.0, endSec: 2.0, fakeProb: 0.16 },
      { startSec: 2.0, endSec: 5.5, fakeProb: 0.94 },
      { startSec: 5.5, endSec: 8.0, fakeProb: 0.87 },
    ],
    spectrogramBase64: stage1.audioWaveformDataUrl || "",
  };
  return res;
}
