import React from "react";
import Spinner from "../components/ui/Spinner";

export default function Loading() {
  return (
    <div className="min-h-[50vh] flex flex-col items-center justify-center p-8 border-2 border-editorial-blue bg-white/60">
      <Spinner label="LOADING VERITAS FORENSIC STUDIO..." size="lg" />
    </div>
  );
}
