"use client";

import React, { useRef } from "react";
import { FastAPIVideoResponse } from "../../types/forensics";
import RiskBar from "../ui/RiskBar";
import FrameTimeline from "./FrameTimeline";

export interface VideoXaiProps {
  stage2: FastAPIVideoResponse;
  previewUrl: string;
}

export function VideoXai({ stage2, previewUrl }: VideoXaiProps) {
  const videoRef = useRef<HTMLVideoElement | null>(null);

  function seekTo(seconds: number) {
    if (videoRef.current) {
      videoRef.current.currentTime = seconds;
    }
  }

  return (
    <div className="grid grid-cols-1 md:grid-cols-2 gap-8 items-start">
      <div className="space-y-4">
        <video
          ref={videoRef}
          src={previewUrl}
          controls
          className="w-full bg-editorial-blue border-2 border-editorial-blue max-h-72"
        />

        <div className="space-y-2">
          <div className="text-[11px] font-bold uppercase tracking-[0.2em] text-editorial-blue">
            Click a Coral Anomaly Window to Seek Video Player:
          </div>
          <div className="flex flex-wrap gap-2">
            {stage2.anomalyTimestamps.map((seg, idx) => (
              <button
                key={idx}
                type="button"
                onClick={() => seekTo(seg.startSec)}
                className="px-3.5 py-1.5 bg-coral text-white text-xs font-bold tracking-wider uppercase hover:opacity-90 transition focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-editorial-blue"
              >
                JUMP {seg.startSec}s–{seg.endSec}s ({seg.dominantArtifact})
              </button>
            ))}
          </div>
        </div>

        {stage2.worstFrameGradcam?.gradcamOverlayBase64 && (
          <div className="space-y-1.5 pt-2">
            <div className="text-[11px] font-bold uppercase tracking-[0.2em] text-editorial-blue">
              Stage 2 Peak Anomaly Frame Grad-CAM (t = {stage2.worstFrameGradcam.timeSec}s, Frame #{stage2.worstFrameGradcam.frameIndex}):
            </div>
            <img
              src={stage2.worstFrameGradcam.gradcamOverlayBase64}
              alt="Worst video frame Grad-CAM overlay"
              className="w-full max-h-56 object-contain bg-editorial-blue border-2 border-editorial-blue p-2"
            />
          </div>
        )}
      </div>

      <div className="space-y-6">
        <FrameTimeline
          frames={stage2.frameTimeline}
          onSeek={(sec) => seekTo(sec)}
        />

        <div className="space-y-3 pt-2 border-t border-editorial-blue/15">
          <div className="text-[11px] font-bold tracking-[0.2em] uppercase text-editorial-blue">
            SPATIOTEMPORAL SUB-MODEL SCORES
          </div>
          <RiskBar
            label="Spatial Face Swap"
            score={stage2.subModelScores.spatialFaceSwap}
            suffixLabel="SCORE"
          />
          <RiskBar
            label="Lip-Sync Phoneme Mismatch"
            score={stage2.subModelScores.lipSyncMismatch}
            suffixLabel="SCORE"
          />
          <RiskBar
            label="Temporal Flicker"
            score={stage2.subModelScores.temporalFlicker}
            suffixLabel="SCORE"
          />
        </div>
      </div>
    </div>
  );
}

export default VideoXai;
