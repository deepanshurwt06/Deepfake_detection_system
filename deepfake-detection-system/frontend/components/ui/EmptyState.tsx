"use client";

import React from "react";
import Link from "next/link";
import DropZone from "../upload/DropZone";
import Badge from "./Badge";

export interface EmptyStateProps {
  eyebrow: string;
  title: string;
  description: string;
}

export function EmptyState({ eyebrow, title, description }: EmptyStateProps) {
  return (
    <div className="border-2 border-editorial-blue bg-white/80 p-8 sm:p-10 space-y-6 animate-fade-up">
      <div className="space-y-2 max-w-2xl">
        <Badge variant="coral">{eyebrow}</Badge>
        <h2 className="text-2xl sm:text-3xl font-display font-black uppercase tracking-tight text-editorial-blue pt-1">
          {title}
        </h2>
        <p className="text-sm text-editorial-blue/80 leading-relaxed">
          {description}
        </p>
      </div>

      <div className="bg-editorial-blue p-6 sm:p-8 text-ivory space-y-4">
        <DropZone id="empty-state-upload" />
        <div className="flex flex-wrap items-center justify-between gap-4 pt-2 border-t border-ivory/15 text-xs">
          <span className="text-ivory/75">
            Upload a file directly above or return to the main Analyzer studio.
          </span>
          <Link
            href="/"
            className="font-bold tracking-[0.2em] uppercase text-coral hover:underline"
          >
            ← GO TO ANALYZER
          </Link>
        </div>
      </div>
    </div>
  );
}

export default EmptyState;
