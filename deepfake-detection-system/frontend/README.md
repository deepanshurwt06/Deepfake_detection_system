# VERITAS — Deepfake Forensic Studio

**VERITAS** is a Next.js 14 (App Router), TypeScript, and Tailwind CSS forensic studio that inspects image, video, and audio files through a two-stage verification pipeline:
1. **Stage 1 (Client-Side Browser Engine, <500ms)**: Computes SHA-256 cryptographic hashes, scans binary EXIF/C2PA/FFmpeg headers, renders HTML5 Canvas Error Level Analysis (ELA) heatmaps, checks video A/V sync drift, and measures Web Audio PCM zero-silence floors.
2. **Stage 2 (FastAPI Neural Explainability Backend)**: Synthesizes weighted forensic verdicts (`25% Stage 1 + 75% Stage 2`), interactive Grad-CAM heatmaps, frame-by-frame probability timelines, vocoder frequency band analysis, and a local SHA-256 takedown incident reporting portal.

## Requirements

- **Node.js 18.17** or newer

## Quick Start

```bash
npm install
npm run dev        # open http://localhost:3000
```

## Operating Modes (Demo Mock vs. Live FastAPI)

- **Demo Mock Mode (Default)**: The app starts in `MODE: DEMO MOCK` so you can test image, video, and audio forensic workflows immediately in the browser with no backend server required.
- **Live FastAPI Mode**: To connect a real FastAPI backend, click the mode button (`MODE: DEMO MOCK`) in the top header to switch to `MODE: LIVE FASTAPI`, and set the backend URL (defaults to `http://localhost:8000`, which calls `POST /predict/image`, `POST /predict/video`, and `POST /predict/audio`).

## Environment Variables

Environment defaults are defined in `.env.example` and pre-copied to `.env.local`:

```bash
NEXT_PUBLIC_FASTAPI_URL=http://localhost:8000
NEXT_PUBLIC_USE_MOCK=true
```
