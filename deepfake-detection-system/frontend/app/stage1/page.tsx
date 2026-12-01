"use client";

import React from "react";
import Link from "next/link";
import Stage1Panel from "../../components/stage1/Stage1Panel";
import EditorialCaption from "../../components/ui/EditorialCaption";
import EmptyState from "../../components/ui/EmptyState";
import { useAnalysis } from "../../hooks/useAnalysis";

export default function Stage1Page() {
  const { stage1, final } = useAnalysis();

  return (
    <div className="space-y-8">
      <div className="flex flex-wrap items-end justify-between gap-4 border-b border-editorial-blue/15 pb-6">
        <EditorialCaption
          lines={[
            "CLIENT-SIDE BROWSER ENGINE",
            "EXIF • C2PA • ELA • PCM ZERO-FLOOR",
            "STAGE 1 AUDIT",
          ]}
          accentLast
        />

        {final && (
          <Link
            href="/xai"
            className="px-4 py-2 bg-coral text-white text-xs font-extrabold tracking-[0.18em] uppercase hover:opacity-90 transition"
          >
            PROCEED TO STAGE 2 XAI STUDIO →
          </Link>
        )}
      </div>

      {stage1 ? (
        <Stage1Panel report={stage1} />
      ) : (
        <EmptyState
          eyebrow="STAGE 1 ENGINE IDLE"
          title="NO MEDIA INSPECTED YET"
          description="Upload an image, video, or audio file below to run the <500ms client-side SHA-256 hash, container header signature scan, and ELA/PCM signal checks."
        />
      )}
    </div>
  );
}
