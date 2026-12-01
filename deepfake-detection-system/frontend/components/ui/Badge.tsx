import React from "react";
import { cn } from "../../lib/utils";

export interface BadgeProps {
  variant?: "blue" | "coral" | "outline";
  children: React.ReactNode;
  className?: string;
}

export function Badge({
  variant = "blue",
  children,
  className,
}: BadgeProps) {
  const styles =
    variant === "coral"
      ? "bg-coral text-white border border-coral"
      : variant === "outline"
      ? "bg-transparent text-editorial-blue border border-editorial-blue"
      : "bg-editorial-blue text-ivory border border-editorial-blue";

  return (
    <span
      className={cn(
        "inline-block px-3 py-1 text-[11px] font-bold tracking-[0.2em] uppercase",
        styles,
        className
      )}
    >
      {children}
    </span>
  );
}

export default Badge;
