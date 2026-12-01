import React from "react";
import { formatPercent } from "../../lib/utils";
import { Stage1Report } from "../../types/forensics";
import Badge from "../ui/Badge";
import SectionCard from "../ui/SectionCard";
import FlagList from "./FlagList";
import MetadataTable from "./MetadataTable";

export interface Stage1PanelProps {
  report: Stage1Report;
}

export function Stage1Panel({ report }: Stage1PanelProps) {
  return (
    <SectionCard
      eyebrow="STEP 2 • INSTANT CLIENT-SIDE FORENSICS (<500MS • ZERO BACKEND)"
      title="STAGE 1 METADATA, C2PA & SIGNAL FLAGS"
      variant="ivory"
      actions={
        <>
          <Badge variant="blue">
            {report.verdictBadge.replace(/_/g, " ")}
          </Badge>
          <Badge variant="coral">
            STAGE 1 ESTIMATED PROBABILITY: {formatPercent(report.stage1FakeScore)}
          </Badge>
        </>
      }
    >
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6 items-start">
        <MetadataTable report={report} />
        <div className="md:col-span-2">
          <FlagList flags={report.flags} />
        </div>
      </div>
    </SectionCard>
  );
}

export default Stage1Panel;
