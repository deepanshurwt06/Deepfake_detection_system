import React from "react";
import { cn } from "../../lib/utils";

export interface FormFieldProps {
  id: string;
  label: string;
  error?: string;
  hint?: string;
  required?: boolean;
  children: React.ReactNode;
  className?: string;
}

export const INPUT_BASE_CLASSES =
  "w-full border-2 border-editorial-blue bg-ivory px-3 py-2 text-xs font-medium text-editorial-blue placeholder:text-editorial-blue/45 focus:outline-none focus:ring-2 focus:ring-coral focus:border-coral transition duration-150";

export function FormField({
  id,
  label,
  error,
  hint,
  required,
  children,
  className,
}: FormFieldProps) {
  return (
    <div className={cn("space-y-1.5", className)}>
      <label
        htmlFor={id}
        className="block text-[11px] font-bold tracking-[0.2em] uppercase text-editorial-blue"
      >
        {label}
        {required && <span className="text-coral ml-1">*</span>}
      </label>
      {children}
      {hint && !error && (
        <p className="text-[11px] text-editorial-blue/70">{hint}</p>
      )}
      {error && (
        <p
          role="alert"
          className="text-[11px] font-bold text-coral tracking-wide"
        >
          {error}
        </p>
      )}
    </div>
  );
}

export default FormField;
