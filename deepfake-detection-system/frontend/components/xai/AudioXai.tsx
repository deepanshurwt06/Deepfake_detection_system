import React from "react";
import { FastAPIAudioResponse, Stage1Report } from "../../types/forensics";
import Badge from "../ui/Badge";
import RiskBar from "../ui/RiskBar";
import SegmentCards from "./SegmentCards";

export interface AudioXaiProps {
  stage1: Stage1Report;
  stage2: FastAPIAudioResponse;
  previewUrl: string;
}

export function AudioXai({ stage1, stage2, previewUrl }: AudioXaiProps) {
  const waveformSrc = stage1.audioWaveformDataUrl || stage2.spectrogramBase64;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <audio src={previewUrl} controls className="w-full md:w-2/3" />
        <Badge variant="coral">
          FLAGGED VOCODER BAND: {stage2.flaggedFrequencyBandHz.lowHz}Hz –{" "}
          {stage2.flaggedFrequencyBandHz.highHz}Hz
        </Badge>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {waveformSrc && (
          <div className="space-y-1.5">
            <div className="text-[11px] font-bold uppercase tracking-[0.2em] text-editorial-blue">
              Stage 1 PCM Waveform (Coral = Digital Silence • Ivory = Voice):
            </div>
            <img
              src={waveformSrc}
              alt="Audio PCM waveform showing voice amplitude and coral zero-silence intervals"
              className="w-full h-36 object-cover border-2 border-editorial-blue bg-editorial-blue"
            />
          </div>
        )}

        {stage2.spectrogramBase64 && (
          <div className="space-y-1.5">
            <div className="text-[11px] font-bold uppercase tracking-[0.2em] text-editorial-blue">
              Stage 2 FastAPI STFT Spectrogram ({stage2.modelName}):
            </div>
            <img
              src={stage2.spectrogramBase64}
              alt="Stage 2 STFT log-power spectrogram from FastAPI backend"
              className="w-full h-36 object-cover border-2 border-editorial-blue bg-editorial-blue"
            />
          </div>
        )}
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 pt-2">
        <RiskBar
          label="Vocoder Phase Artifacts"
          score={stage2.acousticScores.vocoderArtifacts}
          suffixLabel="ANOMALY"
        />
        <RiskBar
          label="Pitch Flatness"
          score={stage2.acousticScores.pitchFlatness}
          suffixLabel="ANOMALY"
        />
        <RiskBar
          label="Breath Cadence Anomaly"
          score={stage2.acousticScores.breathAnomaly}
          suffixLabel="ANOMALY"
        />
        <RiskBar
          label="Noise Floor Inconsistency"
          score={stage2.acousticScores.backgroundNoiseConsistency}
          suffixLabel="ANOMALY"
        />
      </div>

      <SegmentCards segments={stage2.segmentTimeline} />
    </div>
  );
}

export default AudioXai;
