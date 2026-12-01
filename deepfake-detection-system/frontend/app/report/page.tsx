"use client";

import React, { useEffect, useState } from "react";
import EvidenceCard from "../../components/report/EvidenceCard";
import IncidentForm from "../../components/report/IncidentForm";
import IncidentRegistry from "../../components/report/IncidentRegistry";
import EditorialCaption from "../../components/ui/EditorialCaption";
import StackedHeading from "../../components/ui/StackedHeading";
import { useAnalysis } from "../../hooks/useAnalysis";
import { MediaType } from "../../types/forensics";

export default function ReportPage() {
  const { file, stage1, final, reports, addReport } = useAnalysis();

  const [fileName, setFileName] = useState<string>(
    final?.stage1.fileName || stage1?.fileName || file?.name || ""
  );
  const [mediaType, setMediaType] = useState<MediaType>(
    final?.mediaType || stage1?.mediaType || "video"
  );
  const [sha256, setSha256] = useState<string>(
    final?.stage1.sha256 || stage1?.sha256 || ""
  );

  useEffect(() => {
    if (final) {
      setFileName(final.stage1.fileName);
      setMediaType(final.mediaType);
      setSha256(final.stage1.sha256);
    } else if (stage1) {
      setFileName(stage1.fileName);
      setMediaType(stage1.mediaType);
      setSha256(stage1.sha256);
    }
  }, [final, stage1]);

  const initialFakePercent = final
    ? Math.round(final.combinedFakeProbability * 100)
    : stage1
    ? Math.round(stage1.stage1FakeScore * 100)
    : 50;

  const initialDescription = final
    ? `${final.headline} (${final.whyItIsFake[0] || ""})`
    : "";

  return (
    <div className="grid grid-cols-1 lg:grid-cols-12 gap-10 items-start">
      <div className="lg:col-span-5 space-y-6">
        <EditorialCaption
          lines={[
            "PUBLIC INCIDENT REGISTRY",
            "TRUST & SAFETY ESCALATION",
            "DEEPFAKE TAKEDOWN REQUEST",
          ]}
          ruleColor="coral"
          accentLast
        />

        <StackedHeading
          lines={["FLAG", "REPORT", "PROTECT"]}
          accentLast
          size="section"
        />

        <EvidenceCard
          fileName={fileName}
          mediaType={mediaType}
          sha256={sha256}
          fakeProbabilityPercent={
            final
              ? Math.round(final.combinedFakeProbability * 100)
              : stage1
              ? Math.round(stage1.stage1FakeScore * 100)
              : null
          }
          verdictLabel={final ? final.finalVerdict : "STAGE 1"}
          onEvidenceChange={(payload) => {
            setFileName(payload.fileName);
            setMediaType(payload.mediaType);
            setSha256(payload.sha256);
          }}
        />
      </div>

      <div className="lg:col-span-7 space-y-6">
        <IncidentForm
          fileName={fileName}
          mediaType={mediaType}
          sha256={sha256}
          initialFakePercent={initialFakePercent}
          initialDescription={initialDescription}
          onFileNameChange={setFileName}
          onSubmitReport={addReport}
        />

        <IncidentRegistry reports={reports} />
      </div>
    </div>
  );
}
