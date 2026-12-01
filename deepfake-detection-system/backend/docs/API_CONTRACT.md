# DeepShield API & Service Integration Contract

This document is the single source of truth for integrating the **React/Next.js Frontend**, **Explainable AI (XAI) Service**, and **Digital Forensics Service** with the **DeepShield FastAPI Backend**.

All field names and camelCase casing are strictly preserved across the backend pipeline.

---

## 1. Base URL & Authentication

- **Local Development Base URL**: `http://localhost:8000/api/v1`
- **Interactive OpenAPI Docs (Swagger UI)**: `http://localhost:8000/docs`
- **Authentication**:
  - Standard API calls: `Authorization: Bearer <access_token>`
  - Browser `<img src="...">` and PDF download links (`/evidence/{filename}` and `/report`): also accept `?token=<access_token>` as a URL query parameter.

### 1.1 Auth Endpoints

| Method | Path | Request Body / Form | Success Code | Description |
| :--- | :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/auth/register` | JSON `{ "email": "...", "password": "...", "fullName": "..." }` | `201 Created` | Registers user and returns JWT + user object |
| `POST` | `/api/v1/auth/login` | Form `username=<email>&password=<password>` | `200 OK` | OAuth2 form login (used by Swagger UI **Authorize** button) |
| `POST` | `/api/v1/auth/login/json` | JSON `{ "email": "...", "password": "..." }` | `200 OK` | JSON login for React/Next.js frontend |
| `GET` | `/api/v1/auth/me` | *(Bearer token)* | `200 OK` | Returns `{ "id", "email", "fullName", "isActive", "createdAt" }` |

---

## 2. Analysis & Forensics Endpoints

| Method | Path | Auth | Query Params | Success Code | Error Codes |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/analysis/upload` | Header | — | `202 Accepted` | `400`, `401`, `413` (too large), `415` (unsupported format) |
| `GET` | `/api/v1/analysis/{jobId}/status` | Header | — | `200 OK` | `401`, `404` (not found or owned by another user) |
| `GET` | `/api/v1/analysis/{jobId}/result` | Header | `inline_images=true\|false` | `200 OK` | `401`, `404`, `409` (job still processing or failed) |
| `GET` | `/api/v1/analysis/{jobId}/report` | Header or `?token=` | `token=<jwt>` | `200 OK` (`application/pdf`) | `401`, `404`, `409` |
| `GET` | `/api/v1/analysis/{jobId}/evidence/{filename}` | Header or `?token=` | `token=<jwt>` | `200 OK` (`image/png` or `image/jpeg`) | `400` (traversal), `401`, `404` |
| `GET` | `/api/v1/analysis/history` | Header | `limit=20&offset=0` | `200 OK` | `401` |
| `DELETE` | `/api/v1/analysis/{jobId}` | Header | — | `200 OK` | `401`, `404` |
| `GET` | `/api/v1/health` | Public | — | `200 OK` | — |

### 2.1 Upload Response (`202 Accepted`)
```json
{
  "jobId": "job_88412",
  "status": "queued",
  "mediaType": "video",
  "statusUrl": "/api/v1/analysis/job_88412/status",
  "resultUrl": "/api/v1/analysis/job_88412/result"
}
```

### 2.2 Status Polling Response (`200 OK`)
Stages progress in order: `queued` (0%) -> `preprocessing` (15%) -> `detecting` (45%) -> `explaining` (68%) -> `forensics` (82%) -> `fusing` (94%) -> `completed` (100%) | `failed`.
```json
{
  "jobId": "job_88412",
  "status": "processing",
  "stage": "detecting",
  "progress": 45,
  "mediaType": "video",
  "filename": "interview_clip.mp4",
  "createdAt": "2026-10-15T10:30:00Z",
  "updatedAt": "2026-10-15T10:30:02Z",
  "completedAt": null,
  "error": null
}
```

---

## 3. Core Model Data Contracts (2.1 – 2.5)

### 3.1 Contract 2.1: `jobContext` (Backend Preprocessing -> Model Layer Input)
```json
{
  "jobId": "job_88412",
  "mediaType": "video",
  "extractedFramesDir": "/shared_storage/job_88412/frames/",
  "extractedAudioPath": "/shared_storage/job_88412/audio.wav",
  "fps": 30
}
```
*Notes*:
- For `image` jobs, `extractedFramesDir` contains `frame_00000.jpg`, `extractedAudioPath` is `null`, and `fps` is `1`.
- For `audio` jobs, `extractedFramesDir` is `null`, `extractedAudioPath` points to the 16kHz mono WAV file, and `fps` is `0`.
- For silent `video` files (no audio stream), `extractedAudioPath` is `null` and a message is appended to `warnings[]`.

### 3.2 Contract 2.2: `detailedModels` (Multi-Model Video Bundle Mapper)
Produced by `app.services.pipeline.build_detailed_models()` from the per-modality outputs:
- `visualSpatial.fakeProbability` <- mapped from `video.subModelScores.spatialFaceSwap` (or `image.overallFakeProb` for images).
- `visualSpatial.regionalAttention` <- `{mouth: subModelScores.lipSyncMismatch, eyes: subModelScores.eyeBlinkAnomaly, jawline: avg(spatialFaceSwap, lipSyncMismatch), background: subModelScores.backgroundMotion}`.
- `videoTemporal.lipSyncMismatchScore` <- `video.subModelScores.lipSyncMismatch`.
- `videoTemporal.blinkIrregularityScore` <- `video.subModelScores.eyeBlinkAnomaly`.
- `videoTemporal.frameProbabilities[]` <- mapped from `video.frameTimeline[]` (`frameIndex` -> `frame`, `timeSec`, `fakeProb`).
- `audioSpoof.voiceCloneProbability` <- `audio.overallFakeProb`.
- `audioSpoof.vocoderArtifactScore` <- `audio.acousticScores.vocoderArtifacts`.
- `audioSpoof.naturalBreathScore` <- `1.0 - audio.acousticScores.breathAnomaly`.
- `audioSpoof.flaggedFrequencyHz` <- `[audio.flaggedFrequencyBandHz.lowHz, audio.flaggedFrequencyBandHz.highHz]`.

```json
{
  "jobId": "job_88412",
  "inferenceTimeMs": 3420,
  "models": {
    "visualSpatial": {
      "modelName": "EfficientNet-B4-FaceForensics",
      "fakeProbability": 0.93,
      "gradcamOverlayPath": "/api/v1/analysis/job_88412/evidence/worst_frame_gradcam.png",
      "regionalAttention": { "mouth": 0.91, "eyes": 0.78, "jawline": 0.85, "background": 0.08 }
    },
    "videoTemporal": {
      "modelName": "TimeSformer-LipSync",
      "lipSyncMismatchScore": 0.89,
      "blinkIrregularityScore": 0.76,
      "frameProbabilities": [
        { "frame": 0, "timeSec": 0.0, "fakeProb": 0.12 },
        { "frame": 30, "timeSec": 1.0, "fakeProb": 0.15 },
        { "frame": 120, "timeSec": 4.0, "fakeProb": 0.94 }
      ]
    },
    "audioSpoof": {
      "modelName": "Wav2Vec2-RawNet2",
      "voiceCloneProbability": 0.84,
      "vocoderArtifactScore": 0.81,
      "naturalBreathScore": 0.19,
      "flaggedFrequencyHz": [4200, 11000]
    }
  }
}
```

### 3.3 Contract 2.3: IMAGE Model Output (`modelOutputs.image`)
```json
{
  "status": "success",
  "mediaType": "image",
  "modelName": "ViT-Deepfake-Image-v1",
  "inferenceTimeMs": 420,
  "faceDetected": true,
  "overallFakeProb": 0.94,
  "verdict": "FAKE",
  "faceBoundingBox": { "x": 180, "y": 110, "width": 450, "height": 520 },
  "regionalAttentionScores": {
    "eyes": 0.96,
    "mouth": 0.88,
    "nose": 0.42,
    "jawlineAndSkin": 0.91,
    "background": 0.09
  },
  "gradcamBase64": "/api/v1/analysis/job_88412/evidence/image_gradcam.png",
  "simulated": true
}
```
*(Note: By default `gradcamBase64` holds the evidence URL so the database stays lightweight; pass `?inline_images=true` on `/result` to receive the raw `data:image/png;base64,...` string inline.)*

### 3.4 Contract 2.4: VIDEO Model Output (`modelOutputs.video`)
```json
{
  "status": "success",
  "mediaType": "video",
  "modelName": "TimeSformer-LipSync-v1",
  "inferenceTimeMs": 3850,
  "faceDetected": true,
  "overallFakeProb": 0.91,
  "verdict": "FAKE",
  "subModelScores": {
    "spatialFaceSwap": 0.93,
    "temporalFlicker": 0.85,
    "lipSyncMismatch": 0.89,
    "eyeBlinkAnomaly": 0.78,
    "backgroundMotion": 0.07
  },
  "frameTimeline": [
    { "timeSec": 0.0, "frameIndex": 0, "fakeProb": 0.12 },
    { "timeSec": 1.0, "frameIndex": 30, "fakeProb": 0.92 }
  ],
  "anomalyTimestamps": [
    { "startSec": 1.0, "endSec": 2.0, "peakFakeProb": 0.92, "dominantArtifact": "spatialFaceSwap" }
  ],
  "worstFrameGradcam": {
    "timeSec": 1.0,
    "frameIndex": 30,
    "originalFrameBase64": "/api/v1/analysis/job_88412/evidence/worst_frame_original.jpg",
    "gradcamOverlayBase64": "/api/v1/analysis/job_88412/evidence/worst_frame_gradcam.png"
  },
  "simulated": true
}
```

### 3.5 Contract 2.5: AUDIO Model Output (`modelOutputs.audio`)
```json
{
  "status": "success",
  "mediaType": "audio",
  "modelName": "Wav2Vec2-RawNet2-Spoof",
  "inferenceTimeMs": 910,
  "overallFakeProb": 0.88,
  "verdict": "FAKE",
  "acousticScores": {
    "vocoderArtifacts": 0.92,
    "pitchFlatness": 0.81,
    "breathAnomaly": 0.86,
    "backgroundNoiseConsistency": 0.14
  },
  "flaggedFrequencyBandHz": { "lowHz": 4200, "highHz": 11000 },
  "segmentTimeline": [
    { "startSec": 0.0, "endSec": 2.0, "fakeProb": 0.15 },
    { "startSec": 2.0, "endSec": 5.0, "fakeProb": 0.94 }
  ],
  "spectrogramBase64": "/api/v1/analysis/job_88412/evidence/audio_spectrogram.png",
  "simulated": true
}
```

---

## 4. Final Analysis Result JSON (`GET /api/v1/analysis/{jobId}/result`)

```json
{
  "jobId": "job_88412",
  "status": "completed",
  "mediaType": "video",
  "filename": "sample.mp4",
  "verdict": "Deepfake",
  "riskScore": 84,
  "riskLevel": "High",
  "confidence": 0.89,
  "summary": "Deepfake detected (High risk: 84/100, 89% confidence) across analyzed video modalities (video, audio, forensics, xai) [SIMULATED DETECTOR].",
  "modelOutputs": {
    "video": { "...": "Contract 2.4" },
    "audio": { "...": "Contract 2.5" }
  },
  "detailedModels": { "...": "Contract 2.2" },
  "jobContext": { "...": "Contract 2.1" },
  "xai": {
    "xaiScore": 0.895,
    "suspiciousRegions": [
      { "region": "spatialFaceSwap", "attentionScore": 0.93, "modality": "video" }
    ],
    "importantFrames": [
      { "frameIndex": 30, "timeSec": 1.0, "fakeProb": 0.92 }
    ],
    "explanation": "Local XAI attribution (derived from video model activations)...",
    "heatmapPaths": [
      "/api/v1/analysis/job_88412/evidence/worst_frame_gradcam.png",
      "/api/v1/analysis/job_88412/evidence/audio_spectrogram.png"
    ],
    "source": "local_fallback",
    "simulated": true
  },
  "forensics": {
    "forensicScore": 0.44,
    "indicators": [
      { "type": "frame_consistency_flicker", "score": 0.25, "detail": "Inter-frame histogram correlation..." },
      { "type": "container_compression_profile", "score": 0.62, "detail": "Estimated stream bitrate..." }
    ],
    "metadata": {
      "mediaType": "video",
      "fileSizeBytes": 48120,
      "extension": ".mp4",
      "fps": 30,
      "analysisMethod": "local_heuristic_forensics"
    },
    "source": "local_heuristic",
    "heuristic": true
  },
  "fusion": {
    "finalScore": 0.8412,
    "riskScore": 84,
    "verdict": "Deepfake",
    "riskLevel": "High",
    "confidence": 0.891,
    "weightsUsed": { "video": 0.35, "audio": 0.25, "forensics": 0.2, "xai": 0.2 },
    "rawWeights": { "video": 0.35, "image": 0.35, "audio": 0.25, "forensics": 0.2, "xai": 0.2 },
    "componentScores": { "video": 0.91, "audio": 0.88, "forensics": 0.44, "xai": 0.895 },
    "modalitiesPresent": ["video", "audio", "forensics", "xai"]
  },
  "anomalyTimestamps": [
    { "startSec": 1.0, "endSec": 2.0, "peakFakeProb": 0.92, "dominantArtifact": "spatialFaceSwap" }
  ],
  "evidence": [
    {
      "name": "Peak Anomaly Original Frame",
      "type": "frame",
      "filename": "worst_frame_original.jpg",
      "url": "/api/v1/analysis/job_88412/evidence/worst_frame_original.jpg",
      "base64Data": null
    },
    {
      "name": "Peak Anomaly Grad-CAM Overlay",
      "type": "gradcam",
      "filename": "worst_frame_gradcam.png",
      "url": "/api/v1/analysis/job_88412/evidence/worst_frame_gradcam.png",
      "base64Data": null
    }
  ],
  "reportUrl": "/api/v1/analysis/job_88412/report",
  "warnings": [],
  "timings": {
    "preprocessingMs": 140,
    "detectingMs": 185,
    "explainingMs": 4,
    "forensicsMs": 22,
    "fusingMs": 1,
    "totalMs": 355
  },
  "simulated": true
}
```

---

## 5. Teammate Integration Contracts (XAI & Forensics Microservices)

The backend works out-of-the-box without external services. When your teammate's XAI or Forensics services are ready, set `XAI_SERVICE_URL` and/or `FORENSICS_SERVICE_URL` in `.env`.

### 5.1 XAI Service Contract (`POST {XAI_SERVICE_URL}/explain`)

**Request Sent by Backend**:
```json
{
  "jobContext": {
    "jobId": "job_88412",
    "mediaType": "video",
    "extractedFramesDir": "/shared_storage/job_88412/frames/",
    "extractedAudioPath": "/shared_storage/job_88412/audio.wav",
    "fps": 30
  },
  "modelOutputs": {
    "video": { "...": "Contract 2.4" }
  }
}
```

**Expected Response from Teammate's XAI Service (`200 OK`)**:
```json
{
  "xaiScore": 0.87,
  "suspiciousRegions": [
    { "region": "mouth", "attentionScore": 0.92, "modality": "video" }
  ],
  "importantFrames": [
    { "frameIndex": 90, "timeSec": 3.0, "fakeProb": 0.96 }
  ],
  "explanation": "Grad-CAM activations concentrate along the lower lip boundary between 2.0s and 4.2s.",
  "heatmapPaths": [
    "/shared_storage/job_88412/evidence/worst_frame_gradcam.png"
  ],
  "simulated": false
}
```

### 5.2 Forensics Service Contract (`POST {FORENSICS_SERVICE_URL}/analyze`)

**Request Sent by Backend**:
```json
{
  "jobContext": {
    "jobId": "job_88412",
    "mediaType": "video",
    "extractedFramesDir": "/shared_storage/job_88412/frames/",
    "extractedAudioPath": "/shared_storage/job_88412/audio.wav",
    "fps": 30
  }
}
```

**Expected Response from Teammate's Forensics Service (`200 OK`)**:
```json
{
  "forensicScore": 0.78,
  "indicators": [
    { "type": "double_quantization", "score": 0.82, "detail": "GOP quantization matrix mismatch detected." },
    { "type": "frame_consistency", "score": 0.74, "detail": "Color-space boundary discontinuity on face mask." }
  ],
  "metadata": {
    "codec": "h264",
    "container": "mp4",
    "doubleCompressed": true
  },
  "heuristic": false
}
```
