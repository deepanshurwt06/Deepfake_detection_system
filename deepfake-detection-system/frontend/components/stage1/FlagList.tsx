import React from "react";
import { cn } from "../../lib/utils";
import { ForensicFlag } from "../../types/forensics";

export interface FlagListProps {
  flags: ForensicFlag[];
}

export function FlagList({ flags }: FlagListProps) {
  return (
    <div className="space-y-3">
      <div className="text-[11px] font-bold tracking-[0.2em] uppercase text-editorial-blue">
        AUTOMATED STAGE 1 FORENSIC AUDIT ({flags.length} SIGNALS)
      </div>

      <div className="space-y-3">
        {flags.map((flag, idx) => {
          const borderStyle =
            flag.severity === "high"
              ? "border-coral bg-coral/10"
              : flag.severity === "medium"
              ? "border-editorial-blue bg-editorial-blue/5"
              : "border-editorial-blue/40 bg-white/75";

          return (
            <div key={`${flag.field}-${idx}`} className={cn("p-4 border-l-4", borderStyle)}>
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="text-xs font-extrabold uppercase tracking-wider text-editorial-blue">
                  {flag.field}
                </span>
                <span
                  className={cn(
                    "text-xs font-mono font-bold",
                    flag.severity === "high"
                      ? "text-coral"
                      : "text-editorial-blue"
                  )}
                >
                  {flag.value}
                </span>
              </div>
              <p className="text-xs text-editorial-blue/85 mt-1 leading-relaxed">
                {flag.reason}
              </p>
            </div>
          );
        })}
      </div>
    </div>
  );
}

export default FlagList;
