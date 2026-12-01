import React from "react";
import { HIGH_RISK_BAR_THRESHOLD } from "../../lib/constants";
import { cn, formatPercent } from "../../lib/utils";
import { FastAPIAudioResponse } from "../../types/forensics";

export interface SegmentCardsProps {
  segments: FastAPIAudioResponse["segmentTimeline"];
}

export function SegmentCards({ segments }: SegmentCardsProps) {
  return (
    <div className="space-y-2">
      <div className="text-[11px] font-bold tracking-[0.2em] uppercase text-editorial-blue">
        TEMPORAL VOICE SEGMENT ANALYSIS
      </div>
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {segments.map((seg, idx) => {
          const isHigh = seg.fakeProb > HIGH_RISK_BAR_THRESHOLD;
          return (
            <div
              key={idx}
              className={cn(
                "p-4 border-2 text-xs space-y-1",
                isHigh
                  ? "border-coral bg-coral/10 text-editorial-blue"
                  : "border-editorial-blue bg-white text-editorial-blue"
              )}
            >
              <div className="font-black uppercase tracking-wider">
                SEGMENT {seg.startSec}s – {seg.endSec}s
              </div>
              <div
                className={cn(
                  "font-mono font-bold",
                  isHigh ? "text-coral" : "text-editorial-blue"
                )}
              >
                ESTIMATED CLONE PROBABILITY: {formatPercent(seg.fakeProb)}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}

export default SegmentCards;
