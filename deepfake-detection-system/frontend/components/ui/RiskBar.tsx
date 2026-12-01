import React from "react";
import { HIGH_RISK_BAR_THRESHOLD } from "../../lib/constants";
import { cn, formatPercent } from "../../lib/utils";

export interface RiskBarProps {
  label: string;
  score: number; // 0.0 to 1.0
  suffixLabel?: string;
  className?: string;
}

export function RiskBar({
  label,
  score,
  suffixLabel = "ATTENTION",
  className,
}: RiskBarProps) {
  const clamped = Math.max(0, Math.min(1, score));
  const isHighRisk = clamped > HIGH_RISK_BAR_THRESHOLD;
  const percentText = formatPercent(clamped);

  return (
    <div className={cn("space-y-1.5", className)}>
      <div className="flex items-center justify-between text-xs font-bold">
        <span className="uppercase tracking-[0.15em] text-editorial-blue">
          {label}
        </span>
        <span
          className={cn(
            "font-mono",
            isHighRisk ? "text-coral" : "text-editorial-blue"
          )}
        >
          {percentText} {suffixLabel}
        </span>
      </div>
      <div
        className="w-full h-2.5 bg-ivory border border-editorial-blue/30 overflow-hidden"
        role="progressbar"
        aria-valuenow={Math.round(clamped * 100)}
        aria-valuemin={0}
        aria-valuemax={100}
        aria-label={`${label}: ${percentText}`}
      >
        <div
          className={cn(
            "h-full transition-all duration-200",
            isHighRisk ? "bg-coral" : "bg-editorial-blue"
          )}
          style={{ width: percentText }}
        />
      </div>
    </div>
  );
}

export default RiskBar;
