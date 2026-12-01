"use client";

import React, { useRef, useState } from "react";
import { UploadCloud } from "lucide-react";
import { useAnalysis } from "../../hooks/useAnalysis";
import {
  ACCEPTED_MEDIA_ACCEPT,
  MAX_FILE_SIZE_BYTES,
  MAX_FILE_SIZE_MB,
} from "../../lib/constants";
import { isSupportedMediaFile } from "../../lib/mediaType";
import { cn } from "../../lib/utils";
import Spinner from "../ui/Spinner";

export interface DropZoneProps {
  id?: string;
}

export function DropZone({ id = "veritas-media-upload" }: DropZoneProps) {
  const { analyze, status, stage1 } = useAnalysis();
  const inputRef = useRef<HTMLInputElement | null>(null);
  const [isDragging, setIsDragging] = useState(false);
  const [validationError, setValidationError] = useState<string | null>(null);

  function validateAndAnalyze(candidate: File | undefined) {
    if (!candidate) return;
    setValidationError(null);

    if (candidate.size === 0) {
      setValidationError(
        "Uploaded file is empty (0 bytes). Please select a valid image, video, or audio file."
      );
      return;
    }

    if (!isSupportedMediaFile(candidate)) {
      setValidationError(
        "Unsupported file format. Please select an image (JPG, PNG, WEBP), video (MP4, WEBM, MOV), or audio (WAV, MP3) file."
      );
      return;
    }

    if (candidate.size > MAX_FILE_SIZE_BYTES) {
      setValidationError(
        `File exceeds the ${MAX_FILE_SIZE_MB}MB browser forensic limit (${Math.round(
          candidate.size / (1024 * 1024)
        )}MB selected).`
      );
      return;
    }

    void analyze(candidate);
  }

  function handleFileChange(e: React.ChangeEvent<HTMLInputElement>) {
    const selected = e.target.files?.[0];
    validateAndAnalyze(selected);
    e.target.value = "";
  }

  function handleDrop(e: React.DragEvent<HTMLDivElement>) {
    e.preventDefault();
    setIsDragging(false);
    validateAndAnalyze(e.dataTransfer.files?.[0]);
  }

  function handleKeyDown(e: React.KeyboardEvent<HTMLDivElement>) {
    if (e.key === "Enter" || e.key === " ") {
      e.preventDefault();
      inputRef.current?.click();
    }
  }

  const isBusy = status === "stage1" || status === "stage2";

  return (
    <div className="space-y-2">
      <input
        ref={inputRef}
        id={id}
        type="file"
        accept={ACCEPTED_MEDIA_ACCEPT}
        onChange={handleFileChange}
        className="sr-only"
      />

      <div
        role="button"
        tabIndex={0}
        aria-label="Upload image, video, or audio file for deepfake forensic inspection"
        onClick={() => inputRef.current?.click()}
        onKeyDown={handleKeyDown}
        onDragOver={(e) => {
          e.preventDefault();
          setIsDragging(true);
        }}
        onDragLeave={() => setIsDragging(false)}
        onDrop={handleDrop}
        className={cn(
          "border border-dashed bg-editorial-blue-deep p-6 sm:p-8 cursor-pointer transition duration-200 flex flex-col items-center justify-center text-center space-y-3 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-coral",
          isDragging
            ? "border-coral bg-editorial-blue-deep/80"
            : "border-ivory/35 hover:border-coral"
        )}
      >
        <div className="w-11 h-11 rounded-full bg-coral text-white flex items-center justify-center font-bold text-lg shadow">
          <UploadCloud className="w-5 h-5" aria-hidden="true" />
        </div>

        <div aria-live="polite" className="space-y-1">
          {isBusy ? (
            <Spinner
              label={
                status === "stage1"
                  ? "Running Stage 1 Browser Metadata & Signal Scan (<500ms)..."
                  : "Calling Stage 2 FastAPI Neural Explainability Model..."
              }
              className="text-ivory"
            />
          ) : (
            <div className="text-xs sm:text-sm font-bold tracking-[0.15em] uppercase text-ivory">
              Click or Drop Media to Inspect EXIF, C2PA, ELA Heatmap &amp; Neural XAI
            </div>
          )}
        </div>

        <p className="text-xs text-ivory/70 max-w-md leading-relaxed">
          Stage 1 executes in &lt;500ms directly in your browser before sending
          the file to{" "}
          <span className="font-mono text-ivory">
            /predict/{stage1?.mediaType || "media"}
          </span>{" "}
          (max {MAX_FILE_SIZE_MB}MB).
        </p>
      </div>

      {validationError && (
        <div
          role="alert"
          className="bg-coral text-white px-3.5 py-2 text-xs font-bold tracking-wide"
        >
          {validationError}
        </div>
      )}
    </div>
  );
}

export default DropZone;
