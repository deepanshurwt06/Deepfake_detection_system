import React from "react";
import { shortHash } from "../../lib/utils";
import { IncidentReportSubmission } from "../../types/forensics";
import Badge from "../ui/Badge";

export interface IncidentRegistryProps {
  reports: IncidentReportSubmission[];
}

export function IncidentRegistry({ reports }: IncidentRegistryProps) {
  return (
    <div className="border-2 border-editorial-blue bg-editorial-blue text-ivory p-6 space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="text-[11px] font-bold tracking-[0.2em] uppercase text-coral">
          LOCAL BROWSER INCIDENT REGISTRY ({reports.length})
        </div>
        <span className="text-[10px] font-mono text-ivory/70">
          STORED IN LOCALSTORAGE (DEMO ONLY)
        </span>
      </div>

      {reports.length === 0 ? (
        <p className="text-xs text-ivory/75 py-4">
          No incident reports have been logged in this browser session yet.
          Complete the form above to generate a SHA-256 takedown certificate.
        </p>
      ) : (
        <div className="space-y-3">
          {reports.map((rep) => (
            <div
              key={rep.incidentId}
              className="bg-editorial-blue-deep p-4 border-l-4 border-coral text-xs space-y-1.5"
            >
              <div className="flex flex-wrap items-center justify-between gap-2 font-bold">
                <span>
                  {rep.incidentId} • {rep.incidentCategory} ({rep.sourcePlatform})
                </span>
                <Badge
                  variant={
                    rep.status === "FLAGGED_FOR_TAKEDOWN" ? "coral" : "outline"
                  }
                  className={
                    rep.status !== "FLAGGED_FOR_TAKEDOWN"
                      ? "border-ivory/50 text-ivory"
                      : undefined
                  }
                >
                  {rep.status}
                </Badge>
              </div>

              <div className="font-mono text-[11px] text-ivory/80 flex flex-wrap gap-x-3 gap-y-1">
                <span>File: {rep.fileName}</span>
                <span>•</span>
                <span>Est. Score: {rep.fakeProbabilityPercent}%</span>
                <span>•</span>
                <span title={rep.sha256}>
                  SHA-256: {shortHash(rep.sha256, 20)}
                </span>
              </div>

              <div className="text-[11px] text-ivory/75 font-mono break-all">
                URL: {rep.sourceUrl} • Contact: {rep.reporterEmail} •{" "}
                {rep.submittedAt}
              </div>

              <p className="text-ivory/95 pt-1 leading-relaxed">
                {rep.description}
              </p>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

export default IncidentRegistry;
