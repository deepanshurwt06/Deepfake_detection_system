"use client";

import React, { useEffect, useState } from "react";
import { useAnalysis } from "../../hooks/useAnalysis";
import { checkFastAPIHealth } from "../../lib/api/fastapiClient";
import { DEFAULT_FASTAPI_URL } from "../../lib/constants";
import { cn } from "../../lib/utils";

export function ModeSwitcher() {
  const { useMockMode, setUseMockMode, fastApiUrl, setFastApiUrl } =
    useAnalysis();
  const [backendStatus, setBackendStatus] = useState<{
    online: boolean;
    detectorBackend?: string;
  } | null>(null);

  useEffect(() => {
    if (useMockMode) {
      setBackendStatus(null);
      return;
    }
    let mounted = true;
    checkFastAPIHealth(fastApiUrl).then((res) => {
      if (mounted) {
        setBackendStatus(res);
      }
    });
    return () => {
      mounted = false;
    };
  }, [useMockMode, fastApiUrl]);

  return (
    <div className="flex flex-wrap items-center gap-2.5">
      <button
        type="button"
        onClick={() => setUseMockMode(!useMockMode)}
        aria-pressed={!useMockMode}
        className={cn(
          "px-3.5 py-1.5 text-[11px] font-bold tracking-[0.2em] uppercase border-2 transition duration-200 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-coral",
          useMockMode
            ? "bg-ivory border-editorial-blue text-editorial-blue hover:bg-editorial-blue hover:text-ivory"
            : "bg-coral border-coral text-white hover:opacity-90"
        )}
      >
        {useMockMode ? "MODE: DEMO MOCK" : "MODE: LIVE FASTAPI"}
      </button>

      {!useMockMode && (
        <div className="flex items-center gap-2">
          <label htmlFor="fastapi-base-url" className="sr-only">
            FastAPI Base URL
          </label>
          <input
            id="fastapi-base-url"
            type="url"
            value={fastApiUrl}
            onChange={(e) => setFastApiUrl(e.target.value)}
            placeholder={DEFAULT_FASTAPI_URL}
            className="bg-white border-2 border-editorial-blue px-2.5 py-1 text-xs text-editorial-blue font-mono w-48 focus:outline-none focus:ring-2 focus:ring-coral"
          />
          {backendStatus !== null && (
            <span
              className={cn(
                "px-2 py-0.5 text-[10px] font-mono font-bold uppercase border",
                backendStatus.online
                  ? "bg-emerald-100 text-emerald-900 border-emerald-700"
                  : "bg-amber-100 text-amber-900 border-amber-700"
              )}
              title={
                backendStatus.online
                  ? `Connected to FastAPI (${backendStatus.detectorBackend || "active"})`
                  : "FastAPI server not detected at this URL"
              }
            >
              {backendStatus.online
                ? `ONLINE (${backendStatus.detectorBackend || "API"})`
                : "OFFLINE"}
            </span>
          )}
        </div>
      )}
    </div>
  );
}

export default ModeSwitcher;
