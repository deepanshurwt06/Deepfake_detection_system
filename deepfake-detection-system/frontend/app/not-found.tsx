import React from "react";
import Link from "next/link";
import EditorialCaption from "../components/ui/EditorialCaption";
import StackedHeading from "../components/ui/StackedHeading";

export default function NotFound() {
  return (
    <div className="border-2 border-editorial-blue bg-white/75 p-8 sm:p-12 space-y-8">
      <EditorialCaption
        lines={["ROUTE NOT FOUND", "MISSING FORENSIC DOSSIER", "ERROR 404"]}
        accentLast
      />
      <StackedHeading
        lines={["404", "MISSING", "DOSSIER"]}
        accentLast
        size="section"
      />
      <p className="text-sm text-editorial-blue/80 max-w-md">
        The requested forensic route does not exist in VERITAS. Return to the
        primary Analyzer to inspect image, video, or audio media.
      </p>
      <div>
        <Link
          href="/"
          className="inline-block px-5 py-2.5 bg-editorial-blue text-ivory text-xs font-extrabold tracking-[0.2em] uppercase hover:bg-coral transition"
        >
          ← RETURN TO ANALYZER
        </Link>
      </div>
    </div>
  );
}
