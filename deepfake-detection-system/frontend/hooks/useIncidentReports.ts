"use client";

import { useCallback, useEffect, useState } from "react";
import {
  fetchBackendIncidents,
  submitBackendIncident,
} from "../lib/api/fastapiClient";
import {
  DEFAULT_FASTAPI_URL,
  LOCAL_STORAGE_REPORTS_KEY,
} from "../lib/constants";
import { IncidentReportSubmission } from "../types/forensics";

export function useIncidentReports(
  fastApiUrl: string = DEFAULT_FASTAPI_URL,
  useMockMode: boolean = false
) {
  const [reports, setReports] = useState<IncidentReportSubmission[]>([]);

  useEffect(() => {
    let localItems: IncidentReportSubmission[] = [];
    try {
      const raw = window.localStorage.getItem(LOCAL_STORAGE_REPORTS_KEY);
      if (raw) {
        const parsed = JSON.parse(raw) as IncidentReportSubmission[];
        if (Array.isArray(parsed)) {
          localItems = parsed;
          setReports(parsed);
        }
      }
    } catch {
      // Ignore storage access or parse errors in restricted browsing modes
    }

    if (!useMockMode) {
      let mounted = true;
      fetchBackendIncidents(fastApiUrl).then((remoteItems) => {
        if (!mounted || !remoteItems) return;
        const mergedMap = new Map<string, IncidentReportSubmission>();
        for (const item of [...remoteItems, ...localItems]) {
          if (item && item.incidentId && !mergedMap.has(item.incidentId)) {
            mergedMap.set(item.incidentId, item);
          }
        }
        const merged = Array.from(mergedMap.values());
        setReports(merged);
        try {
          window.localStorage.setItem(
            LOCAL_STORAGE_REPORTS_KEY,
            JSON.stringify(merged)
          );
        } catch {
          // ignore
        }
      });
      return () => {
        mounted = false;
      };
    }
  }, [fastApiUrl, useMockMode]);

  const addReport = useCallback(
    (newReport: IncidentReportSubmission) => {
      setReports((prev) => {
        const filtered = prev.filter(
          (r) => r.incidentId !== newReport.incidentId
        );
        const updated = [newReport, ...filtered];
        try {
          window.localStorage.setItem(
            LOCAL_STORAGE_REPORTS_KEY,
            JSON.stringify(updated)
          );
        } catch {
          // Ignore quota or storage restriction errors
        }
        return updated;
      });

      if (!useMockMode) {
        void submitBackendIncident(newReport, fastApiUrl);
      }
    },
    [fastApiUrl, useMockMode]
  );

  return { reports, addReport };
}
