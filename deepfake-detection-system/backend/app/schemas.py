"""
Pydantic Schemas and API Data Contracts for DeepShield-VERITAS (`app/schemas.py`).

Matches the exact TypeScript interfaces in `frontend/types/forensics.ts`:
- `FastAPIImageResponse` (`ImageModelOutput`, Contract 2.3)
- `FastAPIVideoResponse` (`VideoModelOutput`, Contract 2.4)
- `FastAPIAudioResponse` (`AudioModelOutput`, Contract 2.5)
- `IncidentReportSubmission` (`IncidentReportSchema`)
- Analysis job status, result, and history schemas
"""
from __future__ import annotations

from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, Field


# =====================================================================
# 2.1 Job Context Schema (Backend -> Model Layer Input)
# =====================================================================
class JobContextSchema(BaseModel):
    jobId: str = Field(..., example="job_88412")
    mediaType: str = Field(..., example="video")
    extractedFramesDir: Optional[str] = Field(
        default=None, example="/shared_storage/job_88412/frames/"
    )
    extractedAudioPath: Optional[str] = Field(
        default=None, example="/shared_storage/job_88412/audio.wav"
    )
    fps: int = Field(default=30, example=30)


# =====================================================================
# 2.2 Detailed Multi-Model Video Output (detailedModels)
# =====================================================================
class RegionalAttention22(BaseModel):
    mouth: float
    eyes: float
    jawline: float
    background: float


class VisualSpatialModel22(BaseModel):
    modelName: str = "EfficientNet-B4-FaceForensics"
    fakeProbability: float
    gradcamOverlayPath: Optional[str] = None
    regionalAttention: RegionalAttention22


class FrameProbability22(BaseModel):
    frame: int
    timeSec: float
    fakeProb: float


class VideoTemporalModel22(BaseModel):
    modelName: str = "TimeSformer-LipSync"
    lipSyncMismatchScore: float
    blinkIrregularityScore: float
    frameProbabilities: List[FrameProbability22]


class AudioSpoofModel22(BaseModel):
    modelName: str = "Wav2Vec2-RawNet2"
    voiceCloneProbability: float
    vocoderArtifactScore: float
    naturalBreathScore: float
    flaggedFrequencyHz: List[int]


class DetailedModelsBundle(BaseModel):
    visualSpatial: Optional[VisualSpatialModel22] = None
    videoTemporal: Optional[VideoTemporalModel22] = None
    audioSpoof: Optional[AudioSpoofModel22] = None


class DetailedMultiModelOutput(BaseModel):
    jobId: str
    inferenceTimeMs: int
    models: DetailedModelsBundle


# =====================================================================
# 2.3 IMAGE Model Response Schema (Matches FastAPIImageResponse)
# =====================================================================
class FaceBoundingBox(BaseModel):
    x: int
    y: int
    width: int
    height: int


class ImageRegionalAttentionScores(BaseModel):
    eyes: float
    mouth: float
    nose: float
    jawlineAndSkin: float
    background: float


class ImageModelOutput(BaseModel):
    status: Literal["success"] = "success"
    mediaType: Literal["image"] = "image"
    modelName: str = "ViT-Deepfake-Image-v1"
    inferenceTimeMs: int
    faceDetected: bool
    overallFakeProb: float
    verdict: Literal["FAKE", "REAL"]
    faceBoundingBox: FaceBoundingBox
    regionalAttentionScores: ImageRegionalAttentionScores
    gradcamBase64: str
    simulated: bool = True


# =====================================================================
# 2.4 VIDEO Model Response Schema (Matches FastAPIVideoResponse)
# =====================================================================
class VideoSubModelScores(BaseModel):
    spatialFaceSwap: float
    temporalFlicker: float
    lipSyncMismatch: float
    eyeBlinkAnomaly: float
    backgroundMotion: float


class VideoFrameTimelineItem(BaseModel):
    timeSec: float
    frameIndex: int
    fakeProb: float


class AnomalyTimestampItem(BaseModel):
    startSec: float
    endSec: float
    peakFakeProb: float
    dominantArtifact: str


class WorstFrameGradcam(BaseModel):
    timeSec: float
    frameIndex: int
    originalFrameBase64: str
    gradcamOverlayBase64: str


class VideoModelOutput(BaseModel):
    status: Literal["success"] = "success"
    mediaType: Literal["video"] = "video"
    modelName: str = "TimeSformer-LipSync-v1"
    inferenceTimeMs: int
    faceDetected: bool
    overallFakeProb: float
    verdict: Literal["FAKE", "REAL"]
    subModelScores: VideoSubModelScores
    frameTimeline: List[VideoFrameTimelineItem]
    anomalyTimestamps: List[AnomalyTimestampItem]
    worstFrameGradcam: WorstFrameGradcam
    simulated: bool = True


# =====================================================================
# 2.5 AUDIO Model Response Schema (Matches FastAPIAudioResponse)
# =====================================================================
class AcousticScores(BaseModel):
    vocoderArtifacts: float
    pitchFlatness: float
    breathAnomaly: float
    backgroundNoiseConsistency: float


class FlaggedFrequencyBandHz(BaseModel):
    lowHz: int
    highHz: int


class AudioSegmentTimelineItem(BaseModel):
    startSec: float
    endSec: float
    fakeProb: float


class AudioModelOutput(BaseModel):
    status: Literal["success"] = "success"
    mediaType: Literal["audio"] = "audio"
    modelName: str = "Wav2Vec2-RawNet2-Spoof"
    inferenceTimeMs: int
    overallFakeProb: float
    verdict: Literal["FAKE", "REAL"]
    acousticScores: AcousticScores
    flaggedFrequencyBandHz: FlaggedFrequencyBandHz
    segmentTimeline: List[AudioSegmentTimelineItem]
    spectrogramBase64: str
    simulated: bool = True


# =====================================================================
# XAI, Forensics, Fusion & Full Analysis Job Schemas
# =====================================================================
class XAIOutputSchema(BaseModel):
    xaiScore: float
    suspiciousRegions: List[Dict[str, Any]]
    importantFrames: List[Dict[str, Any]]
    explanation: str
    heatmapPaths: List[str]
    source: str = "local_fallback"
    simulated: bool = True


class ForensicIndicator(BaseModel):
    type: str
    score: float
    detail: Optional[str] = None


class ForensicsOutputSchema(BaseModel):
    forensicScore: float
    indicators: List[ForensicIndicator]
    metadata: Dict[str, Any]
    source: str = "local_heuristic"
    heuristic: bool = True


class FusionOutputSchema(BaseModel):
    finalScore: float
    riskScore: int
    verdict: str
    riskLevel: str
    confidence: float
    weightsUsed: Dict[str, float]
    rawWeights: Dict[str, float]
    componentScores: Dict[str, float]
    modalitiesPresent: List[str]


class EvidenceItemSchema(BaseModel):
    name: str
    type: str
    filename: str
    url: str
    base64Data: Optional[str] = None


class UploadAcceptedResponse(BaseModel):
    jobId: str
    status: str
    mediaType: str
    statusUrl: str
    resultUrl: str


class JobStatusResponse(BaseModel):
    jobId: str
    status: str
    stage: str
    progress: int
    mediaType: str
    filename: str
    createdAt: str
    updatedAt: str
    completedAt: Optional[str] = None
    error: Optional[str] = None


class AnalysisResultResponse(BaseModel):
    jobId: str
    status: str
    mediaType: str
    filename: str
    verdict: str
    riskScore: int
    riskLevel: str
    confidence: float
    summary: str
    modelOutputs: Dict[str, Any]
    detailedModels: Dict[str, Any]
    jobContext: JobContextSchema
    xai: XAIOutputSchema
    forensics: ForensicsOutputSchema
    fusion: FusionOutputSchema
    anomalyTimestamps: List[AnomalyTimestampItem]
    evidence: List[EvidenceItemSchema]
    reportUrl: str
    warnings: List[str]
    timings: Dict[str, int]
    simulated: bool


class HistoryItemSchema(BaseModel):
    jobId: str
    status: str
    stage: str
    progress: int
    mediaType: str
    filename: str
    verdict: Optional[str] = None
    riskScore: Optional[float] = None
    riskLevel: Optional[str] = None
    confidence: Optional[float] = None
    simulated: bool
    createdAt: str
    completedAt: Optional[str] = None
    resultUrl: str
    reportUrl: str


class HistoryListResponse(BaseModel):
    total: int
    limit: int
    offset: int
    items: List[HistoryItemSchema]


# =====================================================================
# Incident Report Submission Schema (Matches IncidentReportSubmission)
# =====================================================================
class IncidentReportCreateRequest(BaseModel):
    incidentId: Optional[str] = None
    submittedAt: Optional[str] = None
    fileName: str = Field(..., min_length=1)
    mediaType: Literal["image", "video", "audio"] = "video"
    sha256: str = Field(..., min_length=8)
    fakeProbabilityPercent: int = Field(default=50, ge=0, le=100)
    sourcePlatform: str = "Instagram"
    sourceUrl: str = Field(..., min_length=4)
    incidentCategory: str = "Identity Impersonation"
    urgency: str = "Standard"
    reporterEmail: str = Field(..., min_length=3)
    description: str = Field(..., min_length=10)
    status: Optional[str] = None


class IncidentReportSchema(BaseModel):
    incidentId: str
    submittedAt: str
    fileName: str
    mediaType: str
    sha256: str
    fakeProbabilityPercent: int
    sourcePlatform: str
    sourceUrl: str
    incidentCategory: str
    urgency: str
    reporterEmail: str
    description: str
    status: str


class IncidentReportListResponse(BaseModel):
    total: int
    items: List[IncidentReportSchema]
