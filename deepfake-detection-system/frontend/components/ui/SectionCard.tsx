import React from "react";
import { cn } from "../../lib/utils";

export interface SectionCardProps {
  eyebrow?: string;
  title: string;
  actions?: React.ReactNode;
  variant?: "ivory" | "translucent";
  children: React.ReactNode;
  className?: string;
}

export function SectionCard({
  eyebrow,
  title,
  actions,
  variant = "translucent",
  children,
  className,
}: SectionCardProps) {
  return (
    <section
      className={cn(
        "border-2 border-editorial-blue p-6 sm:p-8 space-y-6 animate-fade-up print-break-inside-avoid",
        variant === "ivory" ? "bg-ivory" : "bg-white/80",
        className
      )}
    >
      <div className="flex flex-wrap items-center justify-between gap-4 border-b border-editorial-blue/20 pb-4">
        <div>
          {eyebrow && (
            <div className="text-[11px] font-bold tracking-[0.2em] uppercase text-coral">
              {eyebrow}
            </div>
          )}
          <h2 className="text-xl sm:text-2xl font-display font-black uppercase tracking-tight text-editorial-blue mt-1">
            {title}
          </h2>
        </div>
        {actions && (
          <div className="flex flex-wrap items-center gap-3">{actions}</div>
        )}
      </div>
      <div>{children}</div>
    </section>
  );
}

export default SectionCard;
