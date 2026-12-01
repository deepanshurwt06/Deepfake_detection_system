"use client";

import React from "react";
import Link from "next/link";
import { useAnalysis } from "../../hooks/useAnalysis";
import CircleArrowButton from "../ui/CircleArrowButton";
import EditorialCaption from "../ui/EditorialCaption";
import StackedHeading from "../ui/StackedHeading";

export interface HeroSectionProps {
  uploadInputId: string;
}

export function HeroSection({ uploadInputId }: HeroSectionProps) {
  const { file, final } = useAnalysis();

  return (
    <div className="lg:col-span-6 flex flex-col justify-between py-2 sm:py-4 space-y-8">
      <EditorialCaption
        lines={[
          "METADATA & PROVENANCE",
          "BRING MORE CLARITY TO",
          "DIGITAL TRUTH",
        ]}
        accentLast
      />

      <StackedHeading lines={["VERIFY", "DECODE", "EXPLAIN"]} size="hero" />

      <div className="flex flex-wrap items-center gap-6 pt-2">
        <CircleArrowButton
          htmlFor={uploadInputId}
          label={file ? "CHANGE MEDIA FILE" : "UPLOAD MEDIA FILE"}
          subLabel="IMAGE • VIDEO • AUDIO"
        />

        {final && (
          <div className="flex flex-wrap items-center gap-3">
            <Link
              href="/xai"
              className="px-4 py-2.5 border-2 border-editorial-blue text-editorial-blue text-xs font-extrabold tracking-[0.18em] uppercase hover:bg-editorial-blue hover:text-ivory transition"
            >
              OPEN XAI STUDIO →
            </Link>
            <Link
              href="/report"
              className="px-4 py-2.5 bg-coral text-white text-xs font-extrabold tracking-[0.18em] uppercase hover:opacity-90 transition"
            >
              REPORT THIS MEDIA →
            </Link>
          </div>
        )}
      </div>
    </div>
  );
}

export default HeroSection;
