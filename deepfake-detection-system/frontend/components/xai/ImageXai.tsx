"use client";

import React, { useState } from "react";
import { cn } from "../../lib/utils";
import {
  FastAPIImageResponse,
  ImageViewMode,
  Stage1Report,
} from "../../types/forensics";
import RegionalBars from "./RegionalBars";

export interface ImageXaiProps {
  stage1: Stage1Report;
  stage2: FastAPIImageResponse;
  previewUrl: string;
}

export function ImageXai({ stage1, stage2, previewUrl }: ImageXaiProps) {
  const [viewMode, setViewMode] = useState<ImageViewMode>("ela");

  const activeSrc =
    viewMode === "original"
      ? previewUrl || stage1.elaHeatmapDataUrl || ""
      : viewMode === "ela"
      ? stage1.elaHeatmapDataUrl || previewUrl || ""
      : stage2.gradcamBase64 || stage1.elaHeatmapDataUrl || previewUrl || "";

  return (
    <div className="grid grid-cols-1 md:grid-cols-2 gap-8 items-start">
      <div className="space-y-4">
        <div
          role="group"
          aria-label="Image forensic overlay selector"
          className="flex flex-wrap gap-2"
        >
          {(["original", "ela", "gradcam"] as const).map((mode) => (
            <button
              key={mode}
              type="button"
              onClick={() => setViewMode(mode)}
              aria-pressed={viewMode === mode}
              className={cn(
                "px-3.5 py-1.5 text-[11px] font-bold tracking-[0.18em] uppercase border-2 transition duration-200 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-coral",
                viewMode === mode
                  ? "bg-editorial-blue text-ivory border-editorial-blue"
                  : "bg-ivory text-editorial-blue border-editorial-blue/30 hover:border-editorial-blue"
              )}
            >
              {mode === "ela"
                ? "STAGE 1: ELA HEATMAP"
                : mode === "gradcam"
                ? "STAGE 2: GRAD-CAM"
                : "ORIGINAL"}
            </button>
          ))}
        </div>

        <div className="bg-editorial-blue p-4 flex flex-col items-center justify-center min-h-[260px]">
          {activeSrc ? (
            <img
              src={activeSrc}
              alt={`Forensic inspection (${viewMode} view)`}
              className="max-h-80 object-contain"
            />
          ) : (
            <div className="text-xs text-ivory/70 font-mono">
              Preview image unavailable
            </div>
          )}
        </div>
      </div>

      <RegionalBars scores={stage2.regionalAttentionScores} />
    </div>
  );
}

export default ImageXai;
