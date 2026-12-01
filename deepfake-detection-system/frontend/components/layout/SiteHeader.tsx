"use client";

import React from "react";
import Link from "next/link";
import ModeSwitcher from "./ModeSwitcher";
import NavLinks from "./NavLinks";

export function SiteHeader() {
  return (
    <header className="no-print border-b border-editorial-blue/15 bg-ivory/95 backdrop-blur-sm sticky top-0 z-30">
      <div className="max-w-7xl mx-auto px-6 py-5 flex flex-wrap items-center justify-between gap-6">
        <Link
          href="/"
          className="font-display text-2xl font-black tracking-tight text-editorial-blue focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-coral"
        >
          VERITAS
        </Link>

        <NavLinks />

        <ModeSwitcher />
      </div>
    </header>
  );
}

export default SiteHeader;
