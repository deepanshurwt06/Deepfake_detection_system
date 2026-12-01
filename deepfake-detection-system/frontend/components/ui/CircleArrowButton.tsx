import React from "react";
import { ArrowRight } from "lucide-react";
import { cn } from "../../lib/utils";

export interface CircleArrowButtonProps {
  label: string;
  subLabel?: string;
  onClick?: () => void;
  htmlFor?: string;
  className?: string;
}

export function CircleArrowButton({
  label,
  subLabel,
  onClick,
  htmlFor,
  className,
}: CircleArrowButtonProps) {
  const inner = (
    <>
      <span
        className="w-14 h-14 rounded-full border-2 border-editorial-blue text-editorial-blue group-hover:bg-coral group-hover:border-coral group-hover:text-white flex items-center justify-center transition duration-200 shrink-0"
        aria-hidden="true"
      >
        <ArrowRight className="w-5 h-5" />
      </span>
      <span className="text-left">
        <span className="block text-xs font-extrabold tracking-[0.2em] uppercase text-editorial-blue group-hover:text-coral transition duration-200">
          {label}
        </span>
        {subLabel && (
          <span className="block text-[11px] font-bold tracking-[0.2em] uppercase text-editorial-blue/70 mt-0.5">
            {subLabel}
          </span>
        )}
      </span>
    </>
  );

  if (htmlFor) {
    return (
      <label
        htmlFor={htmlFor}
        className={cn(
          "group inline-flex items-center gap-4 cursor-pointer focus-within:ring-2 focus-within:ring-coral focus-within:ring-offset-2",
          className
        )}
      >
        {inner}
      </label>
    );
  }

  return (
    <button
      type="button"
      onClick={onClick}
      className={cn(
        "group inline-flex items-center gap-4 cursor-pointer focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-coral focus-visible:ring-offset-2",
        className
      )}
    >
      {inner}
    </button>
  );
}

export default CircleArrowButton;
