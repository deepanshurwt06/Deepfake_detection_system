import React from "react";
import { HIGH_RISK_BAR_THRESHOLD } from "../../lib/constants";
import { cn, formatPercent } from "../../lib/utils";
import { FastAPIVideoResponse } from "../../types/forensics";

export interface FrameTimelineProps {
  frames: FastAPIVideoResponse["frameTimeline"];
  onSeek: (timeSec: number) => void;
}

export function FrameTimeline({ frames, onSeek }: FrameTimelineProps) {
  return (
    <div className="space-y-3">
      <div className="flex items-center justify-between">
        <span className="text-[11px] font-bold tracking-[0.2em] uppercase text-editorial-blue">
          FRAME-BY-FRAME PROBABILITY TIMELINE
        </span>
        <span className="text-[10px] font-mono text-editorial-blue/70">
          CLICK BAR TO SEEK
        </span>
      </div>

      <div className="flex items-end gap-3 h-44 bg-editorial-blue p-5">
        {frames.map((pt, idx) => {
          const isHigh = pt.fakeProb > HIGH_RISK_BAR_THRESHOLD;
          const barHeightPx = Math.max(12, Math.round(pt.fakeProb * 110));

          return (
            <button
              key={idx}
              type="button"
              onClick={() => onSeek(pt.timeSec)}
              title={`Seek to ${pt.timeSec}s (${formatPercent(pt.fakeProb)} estimated fake probability)`}
              aria-label={`Seek to ${pt.timeSec} seconds, ${formatPercent(
                pt.fakeProb
              )} probability`}
              className="flex-1 flex flex-col items-center cursor-pointer group focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-coral"
            >
              <div
                className={cn(
                  "w-full transition duration-150 group-hover:opacity-80",
                  isHigh ? "bg-coral" : "bg-ivory"
                )}
                style={{ height: `${barHeightPx}px` }}
              />
              <span className="text-[10px] font-mono text-ivory mt-2">
                {pt.timeSec}s
              </span>
            </button>
          );
        })}
      </div>
    </div>
  );
}

export default FrameTimeline;
