import React from "react";
import { cn } from "../../lib/utils";

export interface StackedHeadingProps {
  lines: [string, string, string];
  accentLast?: boolean;
  size?: "hero" | "section" | "compact";
  className?: string;
}

const SIZE_CLASSES: Record<NonNullable<StackedHeadingProps["size"]>, string> = {
  hero: "text-5xl sm:text-6xl lg:text-7xl",
  section: "text-4xl sm:text-5xl lg:text-6xl",
  compact: "text-3xl sm:text-4xl",
};

export function StackedHeading({
  lines,
  accentLast = false,
  size = "hero",
  className,
}: StackedHeadingProps) {
  const fontSize = SIZE_CLASSES[size];

  return (
    <h1
      className={cn(
        "font-display font-black uppercase leading-[0.92] tracking-tight select-none space-y-1",
        className
      )}
    >
      <span className={cn("block text-editorial-blue", fontSize)}>
        {lines[0]}
      </span>
      <span className={cn("block text-outline-blue", fontSize)}>
        {lines[1]}
      </span>
      <span
        className={cn(
          "block",
          fontSize,
          accentLast ? "text-coral" : "text-editorial-blue"
        )}
      >
        {lines[2]}
      </span>
    </h1>
  );
}

export default StackedHeading;
