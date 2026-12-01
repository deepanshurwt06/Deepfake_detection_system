# Deepfake Detection System (VERITAS UI + DeepShield FastAPI)

An end-to-end, multimodal **Deepfake Detection & Digital Media Forensics System** combining the **VERITAS Next.js 14 Frontend** (Stage 1 client-side metadata/signal forensics + Stage 2 Explainable AI studio + SHA-256 Incident Takedown Registry) with the **DeepShield FastAPI Backend** (Stage 2 neural inference, OpenCV Haar-Cascade face detection, Grad-CAM attention overlays, STFT log-power spectrograms, SQLite job/incident persistence, and PDF forensic report generation).

---

## 1. Project Overview

The system executes a **Two-Stage Forensic Pipeline** across **Images**, **Videos**, and **Audio** clips:

1. **Stage 1 — Instant Browser Forensics (`<500ms`, Client-Side)**:
   - Computes cryptographic **SHA-256** file digest (`crypto.subtle.digest`).
   - Scans binary container headers for **C2PA** content credentials, **EXIF** camera sensor markers, and AI generator signatures (*Midjourney, Stable Diffusion, ComfyUI, DALL-E, Firefly, SynthID*).
   - Generates client-side **HTML5 Canvas Error Level Analysis (ELA)** heatmaps for images, container **A/V sync drift** diagnostics for videos, and **Web Audio PCM zero-silence floor** waveforms for audio.
2. **Stage 2 — FastAPI Neural Detection & Explainable AI (XAI)**:
   - Sends the media file via `multipart/form-data` to `POST /predict/{image|video|audio}` on the FastAPI backend.
   - Runs modality-specific preprocessing (OpenCV frame extraction, 16 kHz mono WAV normalization) and deepfake detection:
     - **Image (`POST /predict/image`)**: Face bounding-box detection, Grad-CAM attention heatmap overlay (`gradcamBase64`), and regional attention scores (`eyes`, `mouth`, `nose`, `jawlineAndSkin`, `background`).
     - **Video (`POST /predict/video`)**: Frame-level probability timeline (`frameTimeline`), spatiotemporal sub-model scores (`spatialFaceSwap`, `temporalFlicker`, `lipSyncMismatch`, `eyeBlinkAnomaly`, `backgroundMotion`), contiguous anomaly windows (`anomalyTimestamps`), and peak-anomaly frame Grad-CAM overlay (`worstFrameGradcam`).
     - **Audio (`POST /predict/audio`)**: STFT log-power spectrogram (`spectrogramBase64`), acoustic spoof scores (`vocoderArtifacts`, `pitchFlatness`, `breathAnomaly`, `backgroundNoiseConsistency`), flagged vocoder frequency band (`flaggedFrequencyBandHz`), and temporal segment probabilities (`segmentTimeline`).
3. **Stage 3 — Weighted Forensic Rule Engine & Incident Registry**:
   - Synthesizes **25% Stage 1 Metadata/Signal Score + 75% Stage 2 Neural Model Score** into a final verdict (`FAKE`, `SUSPICIOUS`, or `REAL`), risk tier (`CRITICAL`, `HIGH`, `MODERATE`, `LOW`), and human-readable authenticity/manipulation indicators.
   - Persists analysis history and cryptographic takedown incident reports (`GET /incidents`, `POST /incidents`) in SQLite (`deepshield.db`) with downloadable **PDF Forensic Dossiers** (`GET /analysis/{jobId}/report`).

---

## 2. Folder Structure

```text
deepfake-detection-system/
├── frontend/                        # VERITAS Next.js 14 App Router UI (TypeScript + Tailwind CSS)
│   ├── app/
│   │   ├── page.tsx                 # Main Analyzer Page (Upload + Stage 1 + Final Verdict)
│   │   ├── stage1/page.tsx          # Stage 1 Browser Metadata, C2PA & ELA Audit Page
│   │   ├── xai/page.tsx             # Stage 2 Neural Explainability (XAI) Visual Studio
│   │   ├── report/page.tsx          # Cryptographic Deepfake Incident Report & Registry
│   │   ├── layout.tsx               # Editorial typography & global AnalysisProvider
│   │   └── globals.css              # Editorial Ivory / Deep Blue / Coral design system
│   ├── components/
│   │   ├── layout/                  # SiteHeader, NavLinks, ModeSwitcher (Live API vs Demo Mock)
│   │   ├── upload/                  # HeroSection, UploadPanel, DropZone
│   │   ├── stage1/                  # Stage1Panel, MetadataTable, FlagList
│   │   ├── xai/                     # XaiStudio, ImageXai, VideoXai, AudioXai, VerdictBanner
│   │   ├── report/                  # EvidenceCard, IncidentForm, IncidentRegistry
│   │   └── ui/                      # Reusable editorial UI primitives
│   ├── context/AnalysisContext.tsx  # Two-stage pipeline state & SHA-256 caching
│   ├── hooks/                       # useAnalysis, useIncidentReports, useObjectUrl
│   ├── lib/
│   │   ├── api/fastapiClient.ts     # FastAPI client (/health, /predict/*, /incidents)
│   │   ├── stage1/                  # Browser image ELA, video container, and audio PCM engines
│   │   ├── ruleEngine.ts            # 25% Stage 1 + 75% Stage 2 weighted synthesis engine
│   │   ├── constants.ts             # Environment-driven configuration & thresholds
│   │   ├── hash.ts                  # Web Crypto SHA-256 digest computation
│   │   └── mediaType.ts             # Format & MIME validation
│   ├── types/forensics.ts           # Shared TypeScript contracts (Contracts 2.3, 2.4, 2.5)
│   ├── .env.example                 # Frontend environment template
│   ├── .env.local                   # Active local frontend configuration
│   ├── Dockerfile                   # Production Next.js container build
│   └── package.json                 # Pinned frontend dependencies
├── backend/                         # DeepShield FastAPI Stage 2 Server
│   ├── app/
│   │   ├── main.py                  # FastAPI entrypoint, CORS, error handlers, health check
│   │   ├── config.py                # Environment configuration loader
│   │   ├── database.py              # Zero-config SQLite persistence (jobs & incidents)
│   │   ├── schemas.py               # Pydantic schemas matching frontend TypeScript types
│   │   ├── detectors/
│   │   │   ├── base.py              # Abstract detector interface
│   │   │   ├── torch_models.py      # Pre-trained Hugging Face ViT & Wav2Vec2 inference
│   │   │   └── mock.py              # Deterministic OpenCV Haar-Cascade + Grad-CAM + DSP fallback
│   │   ├── routers/
│   │   │   ├── predict.py           # POST /predict/{image|video|audio} & POST /predict
│   │   │   ├── analysis.py          # GET /history, /analysis/{jobId}/result, /report (PDF)
│   │   │   └── incidents.py         # GET /incidents, POST /incidents, DELETE /incidents/{id}
│   │   └── services/
│   │       ├── media.py             # Format validation, video frame sampler, WAV normalizer
│   │       ├── heatmap.py           # OpenCV Haar-Cascade face detection & Grad-CAM rendering
│   │       ├── audio_utils.py       # FFmpeg/native WAV conversion, DSP metrics & STFT spectrogram
│   │       ├── forensics.py         # Server-side EXIF, ELA, and frame histogram checks
│   │       ├── xai.py               # Regional & temporal XAI attribution summary
│   │       ├── fusion.py            # Multimodal weighted risk scoring
│   │       ├── pipeline.py          # Synchronous & asynchronous pipeline orchestrator
│   │       ├── report.py            # ReportLab PDF forensic dossier generator
│   │       └── storage.py           # Streaming upload size guard & evidence artifact storage
│   ├── tests/
│   │   ├── conftest.py              # Synthetic JPEG, AVI video, and WAV audio test fixtures
│   │   └── test_api.py              # End-to-end API & error-case test suite
│   ├── .env.example                 # Backend environment template
│   ├── .env                         # Active local backend configuration
│   ├── Dockerfile                   # Production FastAPI container build
│   ├── requirements.txt             # Pinned Python dependencies
│   └── run.py                       # Uvicorn launcher & `--download-models` CLI utility
├── .env.example                     # Root full-stack environment template
├── docker-compose.yml               # Single-command Docker Compose stack
├── run.sh                           # Single-command launcher for Linux / macOS
├── run.bat                          # Single-command launcher for Windows
└── README.md                        # This documentation
```

---

## 3. Model Weights & Fallback Architecture (Important Note)

The backend supports two detector modes controlled by `DETECTOR_BACKEND` in `backend/.env`:

1. **Automatic Fallback / Deterministic OpenCV + DSP Mode (`MockDetector`)**:
   - **No multi-hundred-MB weight download is required to run the project immediately.**
   - By default, if PyTorch/Transformers or the Hugging Face model weights (`~750 MB`) have not been downloaded into `backend/weights/hf_cache/` yet, `TorchDetector` logs a clear notice on startup and **automatically falls back to `MockDetector`**.
   - `MockDetector` runs **real OpenCV Haar-Cascade face detection**, generates **real blended Grad-CAM heatmap overlays** on decoded image/video frames, computes **real STFT log-power spectrograms** on audio waveforms, and derives deterministic scores seeded by the file's SHA-256 digest (`simulated: true`).
2. **Real Pre-Trained Neural Network Weights (`TorchDetector`, `DETECTOR_BACKEND=torch`)**:
   - Uses two open-source pre-trained models from Hugging Face:
     - **Image & Video Spatial Model**: `dima806/deepfake_vs_real_image_detection` (Vision Transformer ViT-Base fine-tuned on real vs. deepfake faces, with multi-head self-attention rollout for Grad-CAM heatmaps).
     - **Audio Spoof & Voice-Clone Model**: `MelodyMachine/Deepfake-audio-detection-V2` (Wav2Vec2 fine-tuned for synthetic/cloned speech detection).
   - **How to enable & download the real weights (~750 MB)**:
     ```bash
     cd backend
     pip install torch==2.4.1 transformers==4.44.2
     python run.py --download-models
     ```
     Once cached in `backend/weights/hf_cache/`, `/health` and `/predict/*` automatically report `"detectorBackend": "torch"` and `"simulated": false`.

---

## 4. Quick Start — How to Run Everything

### Option A: Single-Command Script (Recommended for Local Development)

**Linux / macOS:**
```bash
chmod +x run.sh
./run.sh
```
*(Optional: run `./run.sh --download-models` to also install `torch`/`transformers` and pre-download the Hugging Face model weights.)*

**Windows (Command Prompt / PowerShell):**
```bat
run.bat
```
*(Optional: run `run.bat --download-models` to also install `torch`/`transformers` and pre-download the Hugging Face model weights.)*

---

### Option B: Docker Compose (Single Command)

```bash
docker compose up --build
```

---

### Option C: Manual Step-by-Step Setup

#### 1. Start the FastAPI Backend (Port 8000)
```bash
cd backend
cp -n .env.example .env
python3 -m venv .venv
source .venv/bin/activate          # On Windows: .venv\Scripts\activate
pip install -r requirements.txt

# (Optional) Install PyTorch & download ~750MB pre-trained Hugging Face weights:
# pip install torch==2.4.1 transformers==4.44.2
# python run.py --download-models

python run.py
```
- Backend API: `http://localhost:8000`
- Interactive Swagger UI: `http://localhost:8000/docs`
- Health Check: `http://localhost:8000/health`

#### 2. Start the Next.js Frontend (Port 3000)
Open a second terminal:
```bash
cd frontend
cp -n .env.example .env.local
npm install
npm run dev
```
- Open `http://localhost:3000` in your browser.
- Ensure the top-right header toggle says **`MODE: LIVE FASTAPI`** and the status badge next to the URL input shows **`ONLINE`**.

---

## 5. API Documentation

All endpoints are mounted at both the root path (`/predict/...`) and under `/api/v1` (`/api/v1/predict/...`).

### 5.1 Health Check
- **`GET /health`** (alias: `GET /api/v1/health`)
  - **Response (`200 OK`)**:
    ```json
    {
      "status": "ok",
      "service": "DeepShield-VERITAS API",
      "version": "1.0.0",
      "configuredBackend": "torch",
      "detectorBackend": "mock (torch fallback)",
      "simulated": true,
      "modelsLoaded": { "image": false, "audio": false },
      "imageModelId": "dima806/deepfake_vs_real_image_detection",
      "audioModelId": "MelodyMachine/Deepfake-audio-detection-V2"
    }
    ```

### 5.2 Synchronous Stage 2 Prediction Endpoints (Consumed by Frontend)
- **`POST /predict/{mediaType}`** (`mediaType` in `image` | `video` | `audio`)
- **`POST /predict`** (auto-detects `mediaType` from uploaded file)
  - **Content-Type**: `multipart/form-data`
  - **Form Fields**:
    - `file` *(required)*: Binary media file (`JPG, PNG, WEBP, GIF, BMP, AVIF` for images; `MP4, WEBM, MOV, MKV, AVI, M4V` for videos; `WAV, MP3, OGG, FLAC, AAC, M4A` for audio; max `100 MB`).
    - `jobId` *(optional)*: Client job identifier (e.g., `job_a1b2c3d4`).
    - `sampleFps` *(optional, video)*: Frame sampling rate in FPS (default `1`).
  - **Responses (`200 OK`)**:
    - **`POST /predict/image`** (`FastAPIImageResponse`):
      ```json
      {
        "status": "success",
        "mediaType": "image",
        "modelName": "ViT-Deepfake-Image-v1",
        "inferenceTimeMs": 58,
        "faceDetected": true,
        "overallFakeProb": 0.89,
        "verdict": "FAKE",
        "faceBoundingBox": { "x": 64, "y": 44, "width": 128, "height": 168 },
        "regionalAttentionScores": {
          "eyes": 0.92,
          "mouth": 0.84,
          "nose": 0.43,
          "jawlineAndSkin": 0.88,
          "background": 0.08
        },
        "gradcamBase64": "data:image/png;base64,...",
        "simulated": true
      }
      ```
    - **`POST /predict/video`** (`FastAPIVideoResponse`):
      Returns `status`, `mediaType: "video"`, `modelName`, `inferenceTimeMs`, `faceDetected`, `overallFakeProb`, `verdict`, `subModelScores`, `frameTimeline[]`, `anomalyTimestamps[]`, and `worstFrameGradcam` (`timeSec`, `frameIndex`, `originalFrameBase64`, `gradcamOverlayBase64`).
    - **`POST /predict/audio`** (`FastAPIAudioResponse`):
      Returns `status`, `mediaType: "audio"`, `modelName`, `inferenceTimeMs`, `overallFakeProb`, `verdict`, `acousticScores`, `flaggedFrequencyBandHz`, `segmentTimeline[]`, and `spectrogramBase64`.
  - **Error Responses**:
    - `400 Bad Request`: Empty (0-byte) file, missing filename, or corrupted/undecodable media stream.
    - `413 Payload Too Large`: Uploaded file exceeds `MAX_UPLOAD_SIZE_MB` (default `100 MB`).
    - `415 Unsupported Media Type`: Unsupported file extension or modality mismatch (e.g., uploading `.wav` to `/predict/image`).

### 5.3 Incident Report & Takedown Registry Endpoints
- **`GET /incidents`**: Returns `{ "total": int, "items": [IncidentReportSubmission, ...] }`.
- **`POST /incidents`**: Persists a submitted deepfake incident takedown report with SHA-256 evidence hash in SQLite (`201 Created`).
- **`DELETE /incidents/{incidentId}`**: Deletes an incident report by ID.

### 5.4 Analysis History & PDF Forensic Report Endpoints
- **`GET /history`** (alias: `GET /analysis/history`): Lists past analysis jobs with verdicts, risk scores, and report URLs.
- **`GET /analysis/{jobId}/result?inline_images=true`**: Retrieves full multimodal fusion, XAI, and forensic breakdown for a job.
- **`GET /analysis/{jobId}/report`**: Generates and downloads a multi-page **PDF Forensic Report** (`application/pdf`) containing embedded Grad-CAM/spectrogram evidence.
- **`DELETE /analysis/{jobId}`**: Deletes a job record and cleans up its workspace directory on disk.

---

## 6. Running Automated Tests

```bash
cd backend
pytest -v
```

---

## 7. Troubleshooting

1. **Header badge shows `OFFLINE` in `MODE: LIVE FASTAPI`**:
   - Confirm the backend is running (`python run.py` inside `backend/`) and reachable at the URL shown in the header input box (default `http://localhost:8000`).
   - Check `CORS_ORIGINS` in `backend/.env` includes your frontend URL (e.g., `http://localhost:3000`).
2. **Video audio track not extracted**:
   - The backend uses system `ffmpeg` or the bundled `imageio-ffmpeg` binary to extract 16 kHz mono WAV tracks from video files. If a video is silent (no audio stream), the pipeline continues cleanly using visual frames and adds a non-fatal note to `warnings`.
3. **Switching between Forced FAKE / REAL Verdicts during Classroom Demos**:
   - Set `FORCE_VERDICT=FAKE` or `FORCE_VERDICT=REAL` in `backend/.env` (when using `MockDetector`) to force deterministic demo outcomes, or leave `FORCE_VERDICT=` blank for natural SHA-256 seeded scoring.
