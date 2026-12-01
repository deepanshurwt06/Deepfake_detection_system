import React from "react";
import { cn } from "../../lib/utils";

export interface EditorialCaptionProps {
  lines: string[];
  accentLast?: boolean;
  tone?: "light" | "dark";
  ruleColor?: "blue" | "coral" | "ivory";
  className?: string;
}

export function EditorialCaption({
  lines,
  accentLast = true,
  tone = "light",
  ruleColor = "blue",
  className,
}: EditorialCaptionProps) {
  const borderClass =
    ruleColor === "coral"
      ? "border-coral"
      : ruleColor === "ivory"
      ? "border-ivory/40"
      : "border-editorial-blue";

  return (
    <div className={cn("border-l-2 pl-4 space-y-1", borderClass, className)}>
      {lines.map((line, index) => {
        const isLast = index === lines.length - 1;
        const textColor =
          isLast && accentLast
            ? "text-coral"
            : tone === "dark"
            ? "text-ivory/80"
            : "text-editorial-blue/80";

        return (
          <p
            key={index}
            className={cn(
              "text-[11px] font-bold tracking-[0.2em] uppercase leading-snug",
              textColor
            )}
          >
            {line}
          </p>
        );
      })}
    </div>
  );
}

export default EditorialCaption;
