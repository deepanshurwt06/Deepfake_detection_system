import React from "react";
import { cn } from "../../lib/utils";

export interface SpinnerProps {
  label?: string;
  size?: "sm" | "md" | "lg";
  className?: string;
}

export function Spinner({
  label = "Analyzing media...",
  size = "md",
  className,
}: SpinnerProps) {
  const dimension =
    size === "sm" ? "w-4 h-4" : size === "lg" ? "w-8 h-8" : "w-5 h-5";

  return (
    <span
      role="status"
      aria-live="polite"
      className={cn("inline-flex items-center gap-2.5", className)}
    >
      <svg
        className={cn("animate-spin text-coral", dimension)}
        xmlns="http://www.w3.org/2000/svg"
        fill="none"
        viewBox="0 0 24 24"
        aria-hidden="true"
      >
        <circle
          className="opacity-25"
          cx="12"
          cy="12"
          r="10"
          stroke="currentColor"
          strokeWidth="3"
        />
        <path
          className="opacity-90"
          fill="currentColor"
          d="M4 12a8 8 0 018-8v3a5 5 0 00-5 5H4z"
        />
      </svg>
      {label && (
        <span className="text-xs font-bold tracking-[0.15em] uppercase">
          {label}
        </span>
      )}
    </span>
  );
}

export default Spinner;
