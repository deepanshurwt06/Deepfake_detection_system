import React from "react";
import { cn } from "../../lib/utils";

export interface ButtonProps
  extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: "coral" | "blue" | "outline";
  size?: "sm" | "md";
}

export function Button({
  variant = "coral",
  size = "md",
  className,
  children,
  type = "button",
  ...props
}: ButtonProps) {
  const variantClasses =
    variant === "coral"
      ? "bg-coral text-white border-2 border-coral hover:opacity-90"
      : variant === "blue"
      ? "bg-editorial-blue text-ivory border-2 border-editorial-blue hover:bg-editorial-blue-deep"
      : "bg-transparent text-editorial-blue border-2 border-editorial-blue hover:bg-editorial-blue hover:text-ivory";

  const sizeClasses =
    size === "sm"
      ? "px-3.5 py-1.5 text-[11px] tracking-[0.18em]"
      : "px-5 py-2.5 text-xs tracking-[0.2em]";

  return (
    <button
      type={type}
      className={cn(
        "inline-flex items-center justify-center gap-2 font-extrabold uppercase transition duration-200 disabled:opacity-50 disabled:cursor-not-allowed focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-coral focus-visible:ring-offset-2",
        variantClasses,
        sizeClasses,
        className
      )}
      {...props}
    >
      {children}
    </button>
  );
}

export default Button;
