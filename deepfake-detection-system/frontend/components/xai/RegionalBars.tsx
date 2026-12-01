import React from "react";
import { FastAPIImageResponse } from "../../types/forensics";
import RiskBar from "../ui/RiskBar";

export interface RegionalBarsProps {
  scores: FastAPIImageResponse["regionalAttentionScores"];
}

const REGION_LABELS: Record<
  keyof FastAPIImageResponse["regionalAttentionScores"],
  string
> = {
  eyes: "Eyes & Irises",
  mouth: "Mouth & Teeth",
  nose: "Nasal Bridge",
  jawlineAndSkin: "Jawline & Skin Blending",
  background: "Background Geometry",
};

export function RegionalBars({ scores }: RegionalBarsProps) {
  const entries = Object.entries(scores) as Array<
    [keyof FastAPIImageResponse["regionalAttentionScores"], number]
  >;

  return (
    <div className="space-y-4">
      <div className="text-[11px] font-bold tracking-[0.2em] uppercase text-editorial-blue">
        REGIONAL FACIAL MANIPULATION ATTENTION
      </div>
      <div className="space-y-3.5">
        {entries.map(([region, score]) => (
          <RiskBar
            key={region}
            label={REGION_LABELS[region] || region}
            score={score}
            suffixLabel="FAKE ATTENTION"
          />
        ))}
      </div>
    </div>
  );
}

export default RegionalBars;
