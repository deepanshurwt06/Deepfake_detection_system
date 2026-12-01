"use client";

import React, { useState } from "react";
import { computeSHA256 } from "../../lib/hash";
import { detectMediaType } from "../../lib/mediaType";
import { shortHash } from "../../lib/utils";
import { MediaType } from "../../types/forensics";

export interface EvidenceCardProps {
  fileName: string;
  mediaType: MediaType;
  sha256: string;
  fakeProbabilityPercent: number | null;
  verdictLabel: string;
  onEvidenceChange: (payload: {
    fileName: string;
    mediaType: MediaType;
    sha256: string;
  }) => void;
}

export function EvidenceCard({
  fileName,
  mediaType,
  sha256,
  fakeProbabilityPercent,
  verdictLabel,
  onEvidenceChange,
}: EvidenceCardProps) {
  const [isHashing, setIsHashing] = useState(false);

  async function handleFileAttach(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;
    setIsHashing(true);
    try {
      const computedHash = await computeSHA256(file);
      const detectedType = detectMediaType(file);
      onEvidenceChange({
        fileName: file.name,
        mediaType: detectedType,
        sha256: computedHash,
      });
    } finally {
      setIsHashing(false);
    }
  }

  return (
    <div className="bg-editorial-blue text-ivory p-6 space-y-4 shadow-lg">
      <div className="text-[11px] font-bold tracking-[0.2em] uppercase text-coral">
        ATTACHED FORENSIC EVIDENCE
      </div>

      <dl className="text-xs space-y-2 font-mono">
        <div className="flex justify-between gap-3 border-b border-ivory/15 pb-1.5">
          <dt className="text-ivory/70">FILE:</dt>
          <dd className="text-white font-bold text-right break-all">
            {fileName || "No file attached yet"}
          </dd>
        </div>
        <div className="flex justify-between gap-3 border-b border-ivory/15 pb-1.5">
          <dt className="text-ivory/70">MEDIA TYPE:</dt>
          <dd className="text-white font-bold uppercase">{mediaType}</dd>
        </div>
        <div className="flex justify-between gap-3 border-b border-ivory/15 pb-1.5">
          <dt className="text-ivory/70">SHA-256:</dt>
          <dd className="text-white font-bold" title={sha256}>
            {isHashing
              ? "Computing SHA-256..."
              : sha256
              ? shortHash(sha256, 22)
              : "Attach file below to hash"}
          </dd>
        </div>
        <div className="flex justify-between gap-3">
          <dt className="text-ivory/70">EST. PROBABILITY:</dt>
          <dd className="text-coral font-bold">
            {fakeProbabilityPercent !== null
              ? `${verdictLabel} (${fakeProbabilityPercent}% Estimated)`
              : "Manual Submission"}
          </dd>
        </div>
      </dl>

      <div className="pt-2 border-t border-ivory/15 space-y-2 no-print">
        <label
          htmlFor="evidence-file-attach"
          className="block text-[10px] font-bold tracking-[0.2em] uppercase text-ivory/80"
        >
          OPTIONAL: ATTACH OR REPLACE MEDIA FOR SHA-256 HASHING
        </label>
        <input
          id="evidence-file-attach"
          type="file"
          accept="image/*,video/*,audio/*"
          onChange={handleFileAttach}
          className="w-full text-xs text-ivory file:mr-3 file:py-1.5 file:px-3 file:border-0 file:text-[11px] file:font-bold file:uppercase file:tracking-wider file:bg-coral file:text-white hover:file:opacity-90 cursor-pointer"
        />
      </div>
    </div>
  );
}

export default EvidenceCard;
