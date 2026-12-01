import React from "react";
import { MediaType } from "../../types/forensics";
import { cn } from "../../lib/utils";

export interface PipelineIndexProps {
  mediaType?: MediaType;
  customIndex?: string;
  tone?: "light" | "dark";
  className?: string;
}

export function PipelineIndex({
  mediaType,
  customIndex,
  tone = "dark",
  className,
}: PipelineIndexProps) {
  const indexText =
    customIndex ||
    (mediaType === "video"
      ? "02 / 03"
      : mediaType === "audio"
      ? "03 / 03"
      : "01 / 03");

  return (
    <div className={cn("inline-flex items-center gap-3", className)}>
      <span
        className={cn(
          "text-[11px] font-bold tracking-[0.2em] uppercase font-mono",
          tone === "dark" ? "text-ivory" : "text-editorial-blue"
        )}
      >
        {indexText}
      </span>
      <span className="w-12 h-[2px] bg-coral inline-block" aria-hidden="true" />
    </div>
  );
}

export default PipelineIndex;
