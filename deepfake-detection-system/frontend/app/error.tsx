"use client";

import React from "react";
import Badge from "../components/ui/Badge";
import Button from "../components/ui/Button";

export default function ErrorBoundary({
  error,
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  return (
    <div className="border-2 border-editorial-blue bg-white/85 p-8 sm:p-12 space-y-4">
      <Badge variant="coral">RUNTIME FORENSIC EXCEPTION</Badge>
      <h1 className="text-3xl font-display font-black uppercase text-editorial-blue">
        UNABLE TO RENDER STUDIO VIEW
      </h1>
      <p className="text-xs font-mono text-editorial-blue/80 max-w-xl">
        {error.message || "An unexpected client exception occurred."}
      </p>
      <div className="pt-2">
        <Button variant="coral" onClick={reset}>
          RETRY VIEW
        </Button>
      </div>
    </div>
  );
}
