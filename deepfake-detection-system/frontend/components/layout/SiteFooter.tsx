"use client";

import React from "react";
import { useAnalysis } from "../../hooks/useAnalysis";
import PipelineIndex from "../ui/PipelineIndex";

export function SiteFooter() {
  const { stage1 } = useAnalysis();

  return (
    <footer className="no-print border-t border-editorial-blue/15 mt-16">
      <div className="max-w-7xl mx-auto px-6 py-8 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
        <div className="space-y-1 max-w-2xl">
          <div className="text-[11px] font-bold tracking-[0.2em] uppercase text-editorial-blue">
            VERITAS • DEEPFAKE FORENSIC STUDIO
          </div>
          <p className="text-xs text-editorial-blue/75 leading-relaxed">
            Disclaimer: All forensic scores represent estimated statistical and
            signal probabilities. Results are indicative for investigative
            triage and are not standalone legal or judicial proof.
          </p>
        </div>

        <PipelineIndex mediaType={stage1?.mediaType} tone="light" />
      </div>
    </footer>
  );
}

export default SiteFooter;
