"use client";

import React from "react";
import Link from "next/link";
import { FinalForensicReport } from "../../types/forensics";
import Button from "../ui/Button";
import SectionCard from "../ui/SectionCard";
import AudioXai from "./AudioXai";
import ImageXai from "./ImageXai";
import VideoXai from "./VideoXai";

export interface XaiStudioProps {
  report: FinalForensicReport;
  previewUrl: string;
}

export function XaiStudio({ report, previewUrl }: XaiStudioProps) {
  return (
    <SectionCard
      eyebrow="STEP 4 • VISUAL PROOF"
      title={`EXPLAINABLE AI (XAI) STUDIO — ${report.mediaType.toUpperCase()}`}
      actions={
        <div className="no-print flex flex-wrap items-center gap-3">
          <Button
            variant="outline"
            size="sm"
            onClick={() => window.print()}
          >
            EXPORT PDF DOSSIER
          </Button>
          <Link
            href="/report"
            className="px-4 py-1.5 bg-coral text-white text-[11px] font-extrabold tracking-[0.18em] uppercase border-2 border-coral hover:opacity-90 transition"
          >
            REPORT INCIDENT →
          </Link>
        </div>
      }
    >
      {report.stage2.mediaType === "image" && (
        <ImageXai
          stage1={report.stage1}
          stage2={report.stage2}
          previewUrl={previewUrl}
        />
      )}

      {report.stage2.mediaType === "video" && (
        <VideoXai stage2={report.stage2} previewUrl={previewUrl} />
      )}

      {report.stage2.mediaType === "audio" && (
        <AudioXai
          stage1={report.stage1}
          stage2={report.stage2}
          previewUrl={previewUrl}
        />
      )}
    </SectionCard>
  );
}

export default XaiStudio;
