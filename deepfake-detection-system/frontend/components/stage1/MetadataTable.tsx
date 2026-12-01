import React from "react";
import { shortHash } from "../../lib/utils";
import { Stage1Report } from "../../types/forensics";

export interface MetadataTableProps {
  report: Stage1Report;
}

export function MetadataTable({ report }: MetadataTableProps) {
  const entries = Object.entries(report.rawMetadata);

  return (
    <div className="bg-editorial-blue text-ivory p-6 space-y-3">
      <div className="text-[11px] font-bold tracking-[0.2em] uppercase text-coral">
        EXTRACTED CONTAINER HEADERS
      </div>

      <dl className="divide-y divide-ivory/15 text-xs">
        <div className="flex justify-between py-2 gap-4">
          <dt className="text-ivory/75 uppercase tracking-wider">File Name</dt>
          <dd className="font-mono font-bold text-white text-right break-all">
            {report.fileName}
          </dd>
        </div>
        <div className="flex justify-between py-2 gap-4">
          <dt className="text-ivory/75 uppercase tracking-wider">Size / MIME</dt>
          <dd className="font-mono font-bold text-white text-right">
            {report.fileSizeKB} KB • {report.mimeType}
          </dd>
        </div>
        <div className="flex justify-between py-2 gap-4">
          <dt className="text-ivory/75 uppercase tracking-wider">SHA-256</dt>
          <dd
            className="font-mono font-bold text-white text-right"
            title={report.sha256}
          >
            {shortHash(report.sha256, 16)}
          </dd>
        </div>
        {entries.map(([key, value]) => (
          <div key={key} className="flex justify-between py-2 gap-4">
            <dt className="text-ivory/75 uppercase tracking-wider">{key}</dt>
            <dd className="font-mono font-bold text-white text-right">
              {String(value)}
            </dd>
          </div>
        ))}
      </dl>
    </div>
  );
}

export default MetadataTable;
