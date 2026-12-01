import React from "react";
import Link from "next/link";
import { formatPercent } from "../../lib/utils";
import { FinalForensicReport } from "../../types/forensics";
import Badge from "../ui/Badge";

export interface VerdictBannerProps {
  report: FinalForensicReport;
}

export function VerdictBanner({ report }: VerdictBannerProps) {
  return (
    <div className="grid grid-cols-1 lg:grid-cols-12 border-2 border-editorial-blue animate-fade-up print-break-inside-avoid">
      <div className="lg:col-span-8 bg-editorial-blue text-ivory p-6 sm:p-8 space-y-3">
        <div className="flex flex-wrap items-center gap-3">
          <Badge variant="coral">
            FINAL VERDICT: {report.finalVerdict}
          </Badge>
          <span className="text-xs font-mono text-ivory/80">
            {report.stage2.modelName} ({report.stage2.inferenceTimeMs}ms)
          </span>
          {report.cachedHit && (
            <span className="px-2.5 py-0.5 border border-ivory/40 text-[10px] font-mono uppercase tracking-widest text-ivory">
              SHA-256 CACHE HIT
            </span>
          )}
        </div>

        <h2 className="text-xl sm:text-2xl font-display font-black tracking-tight text-white">
          {report.headline}
        </h2>

        <p className="text-xs tracking-wider uppercase text-ivory/80 font-mono">
          WEIGHTED SYNTHESIS: 25% STAGE-1 METADATA (
          {formatPercent(report.stage1.stage1FakeScore)}) + 75% STAGE-2 NEURAL
          MODEL ({formatPercent(report.stage2.overallFakeProb)})
        </p>

        <p className="text-[11px] text-ivory/65 pt-1">
          Note: Combined score is an estimated statistical probability for
          forensic triage, not standalone legal proof.
        </p>
      </div>

      <div className="lg:col-span-4 bg-coral text-white p-6 sm:p-8 flex flex-col justify-center items-start lg:items-end">
        <div className="text-5xl sm:text-6xl font-display font-black leading-none">
          {formatPercent(report.combinedFakeProbability)}
        </div>
        <div className="text-[11px] font-bold tracking-[0.2em] uppercase mt-2">
          ESTIMATED PROBABILITY • {report.riskLevel}
        </div>
        <Link
          href="/report"
          className="no-print mt-4 px-4 py-2 bg-editorial-blue text-ivory text-[11px] font-bold tracking-[0.18em] uppercase hover:bg-white hover:text-editorial-blue transition focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-white"
        >
          FILE TAKEDOWN REPORT →
        </Link>
      </div>
    </div>
  );
}

export default VerdictBanner;
