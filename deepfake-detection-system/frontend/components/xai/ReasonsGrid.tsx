import React from "react";

export interface ReasonsGridProps {
  whyItIsFake: string[];
  whyItIsReal: string[];
}

export function ReasonsGrid({ whyItIsFake, whyItIsReal }: ReasonsGridProps) {
  return (
    <div className="grid grid-cols-1 md:grid-cols-2 gap-8 animate-fade-up print-break-inside-avoid">
      <div className="border-2 border-coral bg-white/75 p-6 space-y-4">
        <div className="flex items-center justify-between border-b border-coral/30 pb-3">
          <h3 className="text-[11px] font-bold tracking-[0.2em] uppercase text-coral">
            WHY IT IS FLAGGED AS FAKE
          </h3>
          <span className="text-[11px] font-bold tracking-[0.15em] uppercase text-coral">
            ANOMALY EVIDENCE
          </span>
        </div>
        <ul className="space-y-2.5 text-xs text-editorial-blue list-disc pl-4 font-medium leading-relaxed">
          {whyItIsFake.map((reason, idx) => (
            <li key={idx}>{reason}</li>
          ))}
        </ul>
      </div>

      <div className="border-2 border-editorial-blue bg-white/75 p-6 space-y-4">
        <div className="flex items-center justify-between border-b border-editorial-blue/20 pb-3">
          <h3 className="text-[11px] font-bold tracking-[0.2em] uppercase text-editorial-blue">
            WHY IT IS REAL (AUTHENTIC SIGNALS)
          </h3>
          <span className="text-[11px] font-bold tracking-[0.15em] uppercase text-editorial-blue">
            VERIFIED TRAITS
          </span>
        </div>
        <ul className="space-y-2.5 text-xs text-editorial-blue list-disc pl-4 font-medium leading-relaxed">
          {whyItIsReal.map((reason, idx) => (
            <li key={idx}>{reason}</li>
          ))}
        </ul>
      </div>
    </div>
  );
}

export default ReasonsGrid;
