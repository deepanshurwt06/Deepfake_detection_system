"use client";

import React from "react";
import EditorialCaption from "../../components/ui/EditorialCaption";
import EmptyState from "../../components/ui/EmptyState";
import ReasonsGrid from "../../components/xai/ReasonsGrid";
import VerdictBanner from "../../components/xai/VerdictBanner";
import XaiStudio from "../../components/xai/XaiStudio";
import { useAnalysis } from "../../hooks/useAnalysis";

export default function XaiPage() {
  const { final, previewUrl, error } = useAnalysis();

  return (
    <div className="space-y-8">
      <div className="border-b border-editorial-blue/15 pb-6">
        <EditorialCaption
          lines={[
            "STAGE 2 NEURAL EXPLAINABILITY",
            "GRAD-CAM • FRAME TIMELINE • VOCODER BANDS",
            "VISUAL PROOF STUDIO",
          ]}
          accentLast
        />
      </div>

      {error && (
        <div
          role="alert"
          className="bg-coral text-white p-4 text-sm font-bold tracking-wide"
        >
          {error}
        </div>
      )}

      {final ? (
        <div className="space-y-8">
          <VerdictBanner report={final} />
          <ReasonsGrid
            whyItIsFake={final.whyItIsFake}
            whyItIsReal={final.whyItIsReal}
          />
          <XaiStudio report={final} previewUrl={previewUrl} />
        </div>
      ) : (
        <EmptyState
          eyebrow="XAI STUDIO IDLE"
          title="NO STAGE 2 EXPLAINABILITY REPORT AVAILABLE"
          description="Upload an image, video, or audio file below to execute the two-stage forensic pipeline and inspect Grad-CAM overlays, frame anomaly timelines, and vocoder frequency bands."
        />
      )}
    </div>
  );
}
