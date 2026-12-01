import {
  FastAPIModelResponse,
  IncidentReportSubmission,
  Stage1Report,
} from "../../types/forensics";
import { DEFAULT_FASTAPI_URL } from "../constants";
import { generateMockFastAPIResponse } from "../mock/mockResponses";

// 120s timeout so real pre-trained PyTorch CPU inference on video/audio completes cleanly
const DEFAULT_TIMEOUT_MS = 120000;

function normalizeBaseUrl(fastApiBaseUrl?: string): string {
  return (fastApiBaseUrl || DEFAULT_FASTAPI_URL).trim().replace(/\/+$/, "");
}

export async function checkFastAPIHealth(
  fastApiBaseUrl: string = DEFAULT_FASTAPI_URL
): Promise<{ online: boolean; detectorBackend?: string; simulated?: boolean }> {
  const base = normalizeBaseUrl(fastApiBaseUrl);
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 4000);
  try {
    const res = await fetch(`${base}/health`, {
      method: "GET",
      signal: controller.signal,
    });
    if (!res.ok) {
      return { online: false };
    }
    const data = await res.json();
    return {
      online: data?.status === "ok",
      detectorBackend: data?.detectorBackend,
      simulated: data?.simulated,
    };
  } catch {
    return { online: false };
  } finally {
    clearTimeout(timer);
  }
}

export async function fetchFastAPIModel(
  file: File,
  stage1: Stage1Report,
  fastApiBaseUrl: string = DEFAULT_FASTAPI_URL,
  useMockMode: boolean = false,
  timeoutMs = DEFAULT_TIMEOUT_MS
): Promise<FastAPIModelResponse> {
  if (useMockMode) {
    await new Promise((resolve) => setTimeout(resolve, 900));
    return generateMockFastAPIResponse(stage1);
  }

  const activeBaseUrl = normalizeBaseUrl(fastApiBaseUrl);
  const endpoint = `${activeBaseUrl}/predict/${stage1.mediaType}`;

  const formData = new FormData();
  formData.append("file", file);
  formData.append("jobId", `job_${stage1.sha256.slice(0, 8)}`);
  if (stage1.mediaType === "video") {
    formData.append("sampleFps", "1");
  }

  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);

  try {
    const response = await fetch(endpoint, {
      method: "POST",
      body: formData,
      signal: controller.signal,
    });

    if (!response.ok) {
      let detailMsg = "";
      try {
        const errJson = await response.json();
        if (typeof errJson?.detail === "string") {
          detailMsg = `: ${errJson.detail}`;
        } else if (errJson?.detail) {
          detailMsg = `: ${JSON.stringify(errJson.detail)}`;
        }
      } catch {
        // ignore JSON parse error
      }
      throw new Error(`FastAPI Error (${response.status})${detailMsg}`);
    }

    const data = (await response.json()) as FastAPIModelResponse;
    return data;
  } catch (err: unknown) {
    if (err instanceof DOMException && err.name === "AbortError") {
      throw new Error(
        `Request timed out after ${Math.round(
          timeoutMs / 1000
        )}s. Make sure the FastAPI server is running at ${activeBaseUrl}.`
      );
    }
    if (err instanceof Error && err.message.startsWith("FastAPI Error")) {
      throw err;
    }
    throw new Error(
      `Unable to reach FastAPI Stage 2 backend at ${endpoint}. Make sure the FastAPI server is running at ${activeBaseUrl} (run "python run.py") or switch to MODE: DEMO MOCK.`
    );
  } finally {
    clearTimeout(timer);
  }
}

export async function fetchBackendIncidents(
  fastApiBaseUrl: string = DEFAULT_FASTAPI_URL
): Promise<IncidentReportSubmission[] | null> {
  const base = normalizeBaseUrl(fastApiBaseUrl);
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 4000);
  try {
    const res = await fetch(`${base}/incidents`, {
      method: "GET",
      signal: controller.signal,
    });
    if (!res.ok) return null;
    const data = await res.json();
    if (Array.isArray(data?.items)) {
      return data.items as IncidentReportSubmission[];
    }
    return null;
  } catch {
    return null;
  } finally {
    clearTimeout(timer);
  }
}

export async function submitBackendIncident(
  report: IncidentReportSubmission,
  fastApiBaseUrl: string = DEFAULT_FASTAPI_URL
): Promise<IncidentReportSubmission | null> {
  const base = normalizeBaseUrl(fastApiBaseUrl);
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 5000);
  try {
    const res = await fetch(`${base}/incidents`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(report),
      signal: controller.signal,
    });
    if (!res.ok) return null;
    return (await res.json()) as IncidentReportSubmission;
  } catch {
    return null;
  } finally {
    clearTimeout(timer);
  }
}
