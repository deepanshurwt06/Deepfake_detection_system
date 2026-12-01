// types/forensics.ts
// Complete TypeScript Contract between Next.js Frontend, FastAPI Backend & Incident Report Page

export type MediaType = "image" | "video" | "audio";

export type AnalysisStatus = "idle" | "stage1" | "stage2" | "done" | "error";

export type ImageViewMode = "original" | "ela" | "gradcam";

export interface ForensicFlag {
  severity: "high" | "medium" | "low" | "clean";
  field: string;
  value: string;
  reason: string;
}

export interface Stage1Report {
  sha256: string;
  mediaType: MediaType;
  fileName: string;
  fileSizeKB: number;
  mimeType: string;
  verdictBadge: "VERIFIED_CAMERA" | "METADATA_STRIPPED" | "SUSPICIOUS_CONTAINER" | "AI_SIGNATURE_FOUND";
  stage1FakeScore: number; // 0.0 (Real) to 1.0 (Fake)
  c2paFound: boolean;
  c2paSigner: string | null;
  flags: ForensicFlag[];
  rawMetadata: Record<string, string | number>;
  elaHeatmapDataUrl?: string;       // For Images (HTML5 Canvas ELA in Coral/Blue palette)
  audioWaveformDataUrl?: string;    // For Audio (Web Audio PCM + FFT preview)
  zeroSilenceRatio?: number;        // For Audio (0.0 silence floor check)
  avSyncDriftMs?: number;           // For Video (Audio vs Video container drift)
}

// ============================================================================
// FASTAPI BACKEND RESPONSES (What Your Friend's 3 AI Models Return)
// ============================================================================

export interface FastAPIImageResponse {
  status: "success";
  mediaType: "image";
  modelName: string;
  inferenceTimeMs: number;
  faceDetected: boolean;
  overallFakeProb: number;
  verdict: "FAKE" | "REAL";
  faceBoundingBox: { x: number; y: number; width: number; height: number };
  regionalAttentionScores: {
    eyes: number;
    mouth: number;
    nose: number;
    jawlineAndSkin: number;
    background: number;
  };
  gradcamBase64: string;
}

export interface FastAPIVideoResponse {
  status: "success";
  mediaType: "video";
  modelName: string;
  inferenceTimeMs: number;
  faceDetected: boolean;
  overallFakeProb: number;
  verdict: "FAKE" | "REAL";
  subModelScores: {
    spatialFaceSwap: number;
    temporalFlicker: number;
    lipSyncMismatch: number;
    eyeBlinkAnomaly: number;
    backgroundMotion: number;
  };
  frameTimeline: Array<{
    timeSec: number;
    frameIndex: number;
    fakeProb: number;
  }>;
  anomalyTimestamps: Array<{
    startSec: number;
    endSec: number;
    peakFakeProb: number;
    dominantArtifact: string;
  }>;
  worstFrameGradcam: {
    timeSec: number;
    frameIndex: number;
    originalFrameBase64: string;
    gradcamOverlayBase64: string;
  };
}

export interface FastAPIAudioResponse {
  status: "success";
  mediaType: "audio";
  modelName: string;
  inferenceTimeMs: number;
  overallFakeProb: number;
  verdict: "FAKE" | "REAL";
  acousticScores: {
    vocoderArtifacts: number;
    pitchFlatness: number;
    breathAnomaly: number;
    backgroundNoiseConsistency: number;
  };
  flaggedFrequencyBandHz: {
    lowHz: number;
    highHz: number;
  };
  segmentTimeline: Array<{
    startSec: number;
    endSec: number;
    fakeProb: number;
  }>;
  spectrogramBase64: string;
}

export type FastAPIModelResponse =
  | FastAPIImageResponse
  | FastAPIVideoResponse
  | FastAPIAudioResponse;

// ============================================================================
// STEP 3: FINAL SYNTHESIZED REPORT (Stage 1 + Stage 2 Combined in Next.js)
// ============================================================================

export interface FinalForensicReport {
  jobId: string;
  timestamp: string;
  cachedHit: boolean;
  mediaType: MediaType;
  finalVerdict: "FAKE" | "REAL" | "SUSPICIOUS";
  combinedFakeProbability: number; // 25% Stage 1 + 75% Stage 2 AI Model
  riskLevel: "CRITICAL" | "HIGH" | "MODERATE" | "LOW";
  headline: string;
  whyItIsFake: string[];
  whyItIsReal: string[];
  stage1: Stage1Report;
  stage2: FastAPIModelResponse;
}

// ============================================================================
// STEP 5: USER DEEPFAKE INCIDENT REPORT SUBMISSION (For Report Page)
// ============================================================================

export interface IncidentReportSubmission {
  incidentId: string;
  submittedAt: string;
  fileName: string;
  mediaType: MediaType;
  sha256: string;
  fakeProbabilityPercent: number;
  sourcePlatform: "Instagram" | "YouTube" | "WhatsApp" | "X (Twitter)" | "Telegram" | "Other Web URL";
  sourceUrl: string;
  incidentCategory:
    | "Identity Impersonation"
    | "Financial / Voice Scam"
    | "Political / Election Misinformation"
    | "Non-Consensual Deepfake"
    | "Brand / Executive Spoofing";
  urgency: "Standard" | "High Priority" | "Immediate Takedown";
  reporterEmail: string;
  description: string;
  status: "UNDER_REVIEW" | "FLAGGED_FOR_TAKEDOWN";
}
