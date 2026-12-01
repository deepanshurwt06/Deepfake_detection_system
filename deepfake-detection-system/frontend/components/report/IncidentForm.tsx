"use client";

import React, { useEffect, useState } from "react";
import {
  INCIDENT_CATEGORIES,
  SOURCE_PLATFORMS,
  URGENCY_LEVELS,
} from "../../lib/constants";
import {
  generateIncidentId,
  isValidEmail,
  isValidHttpUrl,
} from "../../lib/utils";
import { IncidentReportSubmission, MediaType } from "../../types/forensics";
import Button from "../ui/Button";
import FormField, { INPUT_BASE_CLASSES } from "../ui/FormField";

export interface IncidentFormProps {
  fileName: string;
  mediaType: MediaType;
  sha256: string;
  initialFakePercent: number;
  initialDescription: string;
  onFileNameChange: (name: string) => void;
  onSubmitReport: (report: IncidentReportSubmission) => void;
}

interface ValidationErrors {
  fileName?: string;
  sha256?: string;
  sourceUrl?: string;
  reporterEmail?: string;
  description?: string;
}

export function IncidentForm({
  fileName,
  mediaType,
  sha256,
  initialFakePercent,
  initialDescription,
  onFileNameChange,
  onSubmitReport,
}: IncidentFormProps) {
  const [sourcePlatform, setSourcePlatform] =
    useState<IncidentReportSubmission["sourcePlatform"]>("Instagram");
  const [incidentCategory, setIncidentCategory] =
    useState<IncidentReportSubmission["incidentCategory"]>(
      "Identity Impersonation"
    );
  const [urgency, setUrgency] =
    useState<IncidentReportSubmission["urgency"]>("Immediate Takedown");
  const [sourceUrl, setSourceUrl] = useState("");
  const [fakeScore, setFakeScore] = useState<number>(initialFakePercent);
  const [reporterEmail, setReporterEmail] = useState("");
  const [description, setDescription] = useState(initialDescription);
  const [errors, setErrors] = useState<ValidationErrors>({});
  const [successBanner, setSuccessBanner] = useState<string | null>(null);

  useEffect(() => {
    setFakeScore(initialFakePercent);
  }, [initialFakePercent]);

  useEffect(() => {
    if (initialDescription && !description) {
      setDescription(initialDescription);
    }
  }, [initialDescription, description]);

  function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setSuccessBanner(null);

    const nextErrors: ValidationErrors = {};
    if (!fileName.trim()) {
      nextErrors.fileName =
        "Provide the evidence file name or attach a media file on the left.";
    }
    if (!sha256.trim()) {
      nextErrors.sha256 =
        "A SHA-256 hash is required. Analyze a file first or attach evidence on the left to compute its hash.";
    }
    if (!isValidHttpUrl(sourceUrl)) {
      nextErrors.sourceUrl =
        "Enter a valid http:// or https:// URL where the suspected media was published.";
    }
    if (!isValidEmail(reporterEmail)) {
      nextErrors.reporterEmail =
        "Enter a valid contact email address (e.g., investigator@domain.org).";
    }
    if (description.trim().length < 10) {
      nextErrors.description =
        "Please include at least 10 characters describing the incident context and forensic indicators.";
    }

    if (Object.keys(nextErrors).length > 0) {
      setErrors(nextErrors);
      return;
    }

    setErrors({});
    const clampedScore = Math.max(0, Math.min(100, Math.round(fakeScore)));
    const entry: IncidentReportSubmission = {
      incidentId: generateIncidentId(),
      submittedAt: new Date().toLocaleString(),
      fileName: fileName.trim(),
      mediaType,
      sha256: sha256.trim(),
      fakeProbabilityPercent: clampedScore,
      sourcePlatform,
      sourceUrl: sourceUrl.trim(),
      incidentCategory,
      urgency,
      reporterEmail: reporterEmail.trim(),
      description: description.trim(),
      status:
        urgency === "Immediate Takedown"
          ? "FLAGGED_FOR_TAKEDOWN"
          : "UNDER_REVIEW",
    };

    onSubmitReport(entry);
    setSuccessBanner(
      `Incident ${entry.incidentId} logged locally with SHA-256 cryptographic proof.`
    );
    setSourceUrl("");
  }

  return (
    <form
      onSubmit={handleSubmit}
      noValidate
      className="border-2 border-editorial-blue bg-white/85 p-6 sm:p-8 space-y-5"
    >
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-editorial-blue/20 pb-3">
        <h2 className="text-lg font-display font-black uppercase tracking-wider text-editorial-blue">
          SUBMIT DEEPFAKE INCIDENT REPORT
        </h2>
        <span className="text-[11px] font-bold tracking-[0.2em] uppercase text-coral">
          FORM 01 / TAKEDOWN
        </span>
      </div>

      <p className="text-xs text-editorial-blue/75 bg-ivory border-l-2 border-editorial-blue px-3 py-2">
        Demo Notice: Submitted incident reports are stored locally in your
        browser (<span className="font-mono">localStorage</span>) for this
        demonstration and are not transmitted to external platforms.
      </p>

      {successBanner && (
        <div
          role="status"
          aria-live="polite"
          className="bg-editorial-blue text-ivory p-3.5 text-xs font-bold tracking-wider uppercase"
        >
          ✓ {successBanner}
        </div>
      )}

      {errors.sha256 && (
        <div
          role="alert"
          className="bg-coral/15 border-l-4 border-coral p-3 text-xs font-bold text-coral"
        >
          {errors.sha256}
        </div>
      )}

      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
        <FormField
          id="report-file-name"
          label="Evidence File Name"
          required
          error={errors.fileName}
        >
          <input
            id="report-file-name"
            type="text"
            value={fileName}
            onChange={(e) => onFileNameChange(e.target.value)}
            placeholder="suspect_clip.mp4"
            className={INPUT_BASE_CLASSES}
          />
        </FormField>

        <FormField
          id="report-fake-score"
          label="Estimated AI Probability (%)"
          required
        >
          <input
            id="report-fake-score"
            type="number"
            min={0}
            max={100}
            value={fakeScore}
            onChange={(e) => setFakeScore(Number(e.target.value))}
            className={`${INPUT_BASE_CLASSES} font-mono font-bold`}
          />
        </FormField>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
        <FormField id="report-platform" label="Source Platform" required>
          <select
            id="report-platform"
            value={sourcePlatform}
            onChange={(e) =>
              setSourcePlatform(
                e.target.value as IncidentReportSubmission["sourcePlatform"]
              )
            }
            className={`${INPUT_BASE_CLASSES} font-bold`}
          >
            {SOURCE_PLATFORMS.map((p) => (
              <option key={p} value={p}>
                {p}
              </option>
            ))}
          </select>
        </FormField>

        <FormField id="report-category" label="Harm / Incident Category" required>
          <select
            id="report-category"
            value={incidentCategory}
            onChange={(e) =>
              setIncidentCategory(
                e.target.value as IncidentReportSubmission["incidentCategory"]
              )
            }
            className={`${INPUT_BASE_CLASSES} font-bold`}
          >
            {INCIDENT_CATEGORIES.map((c) => (
              <option key={c} value={c}>
                {c}
              </option>
            ))}
          </select>
        </FormField>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
        <FormField
          id="report-source-url"
          label="Suspect Post / Media URL"
          required
          error={errors.sourceUrl}
        >
          <input
            id="report-source-url"
            type="url"
            value={sourceUrl}
            onChange={(e) => setSourceUrl(e.target.value)}
            placeholder="https://instagram.com/p/..."
            className={INPUT_BASE_CLASSES}
          />
        </FormField>

        <FormField id="report-urgency" label="Urgency Level" required>
          <select
            id="report-urgency"
            value={urgency}
            onChange={(e) =>
              setUrgency(e.target.value as IncidentReportSubmission["urgency"])
            }
            className={`${INPUT_BASE_CLASSES} font-bold`}
          >
            {URGENCY_LEVELS.map((u) => (
              <option key={u} value={u}>
                {u}
              </option>
            ))}
          </select>
        </FormField>
      </div>

      <FormField
        id="report-email"
        label="Reporter Contact Email"
        required
        error={errors.reporterEmail}
      >
        <input
          id="report-email"
          type="email"
          value={reporterEmail}
          onChange={(e) => setReporterEmail(e.target.value)}
          placeholder="investigator@organization.org"
          className={INPUT_BASE_CLASSES}
        />
      </FormField>

      <FormField
        id="report-description"
        label="Forensic Notes & Context"
        required
        error={errors.description}
      >
        <textarea
          id="report-description"
          rows={3}
          value={description}
          onChange={(e) => setDescription(e.target.value)}
          placeholder="Describe who is being impersonated or how the synthetic media is being distributed..."
          className={INPUT_BASE_CLASSES}
        />
      </FormField>

      <div className="no-print flex flex-wrap gap-3 pt-2">
        <Button type="submit" variant="coral">
          REGISTER INCIDENT REPORT →
        </Button>
        <Button
          type="button"
          variant="outline"
          onClick={() => window.print()}
        >
          EXPORT PDF CERTIFICATE
        </Button>
      </div>
    </form>
  );
}

export default IncidentForm;
