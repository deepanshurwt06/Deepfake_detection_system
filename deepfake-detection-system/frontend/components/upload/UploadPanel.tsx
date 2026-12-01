"use client";

import React from "react";
import { useAnalysis } from "../../hooks/useAnalysis";
import { shortHash } from "../../lib/utils";
import Badge from "../ui/Badge";
import BotanicalSprig from "../ui/BotanicalSprig";
import EditorialCaption from "../ui/EditorialCaption";
import PipelineIndex from "../ui/PipelineIndex";
import DropZone from "./DropZone";

export interface UploadPanelProps {
  uploadInputId: string;
}

export function UploadPanel({ uploadInputId }: UploadPanelProps) {
  const { file, stage1, final } = useAnalysis();

  return (
    <div className="lg:col-span-6 relative">
      {/* Decorative hand-drawn Coral Botanical Sprig overlapping ivory & cobalt boundary */}
      <BotanicalSprig className="w-44 h-72 absolute -left-16 -bottom-6 z-20" />

      <div className="bg-editorial-blue text-ivory p-6 sm:p-10 relative z-10 flex flex-col justify-between min-h-[430px] shadow-xl">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="space-y-2">
            <Badge variant="coral">TWO-STAGE FORENSIC PIPELINE</Badge>
            <h2 className="text-lg sm:text-xl font-bold tracking-wide text-ivory pt-1 break-all">
              {file ? file.name : "Drop or Select Media to Inspect"}
            </h2>
          </div>

          <EditorialCaption
            lines={["STAGE 1: BROWSER", "STAGE 2: FASTAPI", "XAI VERDICT"]}
            tone="dark"
            ruleColor="ivory"
            accentLast
          />
        </div>

        <div className="my-6">
          <DropZone id={uploadInputId} />
        </div>

        <div className="flex flex-wrap items-center justify-between gap-4 pt-3 border-t border-ivory/15">
          <div className="text-xs font-mono text-ivory/85 flex items-center gap-2">
            <span>
              {stage1
                ? `SHA-256: ${shortHash(stage1.sha256, 18)}`
                : "AWAITING MEDIA INPUT"}
            </span>
            {final?.cachedHit && (
              <span className="px-2 py-0.5 bg-coral text-white text-[10px] font-sans font-bold tracking-wider uppercase">
                CACHED HIT
              </span>
            )}
          </div>

          <PipelineIndex mediaType={stage1?.mediaType} tone="dark" />
        </div>
      </div>
    </div>
  );
}

export default UploadPanel;
