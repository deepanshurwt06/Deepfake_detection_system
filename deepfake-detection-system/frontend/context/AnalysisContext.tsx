"use client";

import React, { createContext, useCallback, useRef, useState } from "react";
import { useIncidentReports } from "../hooks/useIncidentReports";
import { useObjectUrl } from "../hooks/useObjectUrl";
import { fetchFastAPIModel } from "../lib/api/fastapiClient";
import { DEFAULT_FASTAPI_URL, DEFAULT_USE_MOCK } from "../lib/constants";
import { computeSHA256 } from "../lib/hash";
import { synthesizeFinalReport } from "../lib/ruleEngine";
import { runStage1 } from "../lib/stage1";
import {
  AnalysisStatus,
  FinalForensicReport,
  IncidentReportSubmission,
  Stage1Report,
} from "../types/forensics";

export interface AnalysisContextValue {
  file: File | null;
  previewUrl: string;
  stage1: Stage1Report | null;
  final: FinalForensicReport | null;
  status: AnalysisStatus;
  error: string | null;
  useMockMode: boolean;
  fastApiUrl: string;
  reports: IncidentReportSubmission[];
  setUseMockMode: (val: boolean) => void;
  setFastApiUrl: (url: string) => void;
  analyze: (nextFile: File) => Promise<void>;
  reset: () => void;
  addReport: (report: IncidentReportSubmission) => void;
}

export const AnalysisContext = createContext<AnalysisContextValue | undefined>(
  undefined
);

export function AnalysisProvider({ children }: { children: React.ReactNode }) {
  const [file, setFile] = useState<File | null>(null);
  const [stage1, setStage1] = useState<Stage1Report | null>(null);
  const [final, setFinal] = useState<FinalForensicReport | null>(null);
  const [status, setStatus] = useState<AnalysisStatus>("idle");
  const [error, setError] = useState<string | null>(null);
  const [useMockMode, setUseMockMode] = useState<boolean>(DEFAULT_USE_MOCK);
  const [fastApiUrl, setFastApiUrl] = useState<string>(DEFAULT_FASTAPI_URL);

  const previewUrl = useObjectUrl(file);
  const { reports, addReport } = useIncidentReports(fastApiUrl, useMockMode);
  const cacheRef = useRef<Map<string, FinalForensicReport>>(new Map());

  const analyze = useCallback(
    async (nextFile: File) => {
      setFile(nextFile);
      setError(null);
      setFinal(null);
      setStatus("stage1");

      try {
        const sha256 = await computeSHA256(nextFile);
        const s1 = await runStage1(nextFile, sha256);
        setStage1(s1);

        const cacheKey = `${sha256}_${useMockMode ? "mock" : fastApiUrl}`;
        const cached = cacheRef.current.get(cacheKey);
        if (cached) {
          setFinal({
            ...cached,
            cachedHit: true,
            timestamp: new Date().toLocaleTimeString(),
          });
          setStatus("done");
          return;
        }

        setStatus("stage2");
        const stage2Response = await fetchFastAPIModel(
          nextFile,
          s1,
          fastApiUrl,
          useMockMode
        );
        const synthesized = synthesizeFinalReport(s1, stage2Response, false);
        cacheRef.current.set(cacheKey, synthesized);
        setFinal(synthesized);
        setStatus("done");
      } catch (err: unknown) {
        const message =
          err instanceof Error
            ? err.message
            : "An unexpected error occurred during forensic analysis.";
        setError(message);
        setStatus("error");
      }
    },
    [fastApiUrl, useMockMode]
  );

  const reset = useCallback(() => {
    setFile(null);
    setStage1(null);
    setFinal(null);
    setError(null);
    setStatus("idle");
  }, []);

  return (
    <AnalysisContext.Provider
      value={{
        file,
        previewUrl,
        stage1,
        final,
        status,
        error,
        useMockMode,
        fastApiUrl,
        reports,
        setUseMockMode,
        setFastApiUrl,
        analyze,
        reset,
        addReport,
      }}
    >
      {children}
    </AnalysisContext.Provider>
  );
}
