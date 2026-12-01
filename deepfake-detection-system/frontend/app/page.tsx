"use client";

import React from "react";
import Link from "next/link";
import Stage1Panel from "../components/stage1/Stage1Panel";
import HeroSection from "../components/upload/HeroSection";
import UploadPanel from "../components/upload/UploadPanel";
import ReasonsGrid from "../components/xai/ReasonsGrid";
import VerdictBanner from "../components/xai/VerdictBanner";
import { useAnalysis } from "../hooks/useAnalysis";

const UPLOAD_INPUT_ID = "veritas-hero-upload";

export default function AnalyzerPage() {
  const { stage1, final, error } = useAnalysis();

  return (
    <div className="space-y-12">
      <section className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-stretch">
        <HeroSection uploadInputId={UPLOAD_INPUT_ID} />
        <UploadPanel uploadInputId={UPLOAD_INPUT_ID} />
      </section>

      {error && (
        <div
          role="alert"
          className="bg-coral text-white p-4 text-sm font-bold tracking-wide border-2 border-editorial-blue"
        >
          {error}
        </div>
      )}

      {stage1 && <Stage1Panel report={stage1} />}

      {final && (
        <section className="space-y-8">
          <VerdictBanner report={final} />
          <ReasonsGrid
            whyItIsFake={final.whyItIsFake}
            whyItIsReal={final.whyItIsReal}
          />

          <div className="no-print flex flex-wrap items-center justify-between gap-4 border-2 border-editorial-blue bg-white/80 p-6">
            <div>
              <div className="text-[11px] font-bold tracking-[0.2em] uppercase text-coral">
                NEXT FORENSIC WORKFLOW STEPS
              </div>
              <p className="text-sm font-bold text-editorial-blue mt-0.5">
                Inspect regional heatmaps, frame timelines, or file a cryptographic
                takedown dossier.
              </p>
            </div>
            <div className="flex flex-wrap gap-3">
              <Link
                href="/xai"
                className="px-5 py-2.5 bg-editorial-blue text-ivory text-xs font-extrabold tracking-[0.2em] uppercase hover:bg-editorial-blue-deep transition"
              >
                OPEN XAI STUDIO →
              </Link>
              <Link
                href="/report"
                className="px-5 py-2.5 bg-coral text-white text-xs font-extrabold tracking-[0.2em] uppercase hover:opacity-90 transition"
              >
                REPORT MEDIA →
              </Link>
            </div>
          </div>
        </section>
      )}
    </div>
  );
}
