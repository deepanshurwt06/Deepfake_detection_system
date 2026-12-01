"use client";

import React from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useAnalysis } from "../../hooks/useAnalysis";
import { NAV_ITEMS } from "../../lib/constants";
import { cn } from "../../lib/utils";

export function NavLinks() {
  const pathname = usePathname();
  const { stage1, final } = useAnalysis();

  return (
    <nav
      aria-label="Primary forensic navigation"
      className="flex flex-wrap items-center gap-6 sm:gap-8 text-[11px] font-bold tracking-[0.2em] uppercase"
    >
      {NAV_ITEMS.map((item) => {
        const isActive =
          item.href === "/"
            ? pathname === "/"
            : pathname.startsWith(item.href);

        const hasDataDot =
          (item.href === "/stage1" && Boolean(stage1)) ||
          (item.href === "/xai" && Boolean(final));

        return (
          <Link
            key={item.href}
            href={item.href}
            aria-current={isActive ? "page" : undefined}
            className={cn(
              "relative py-1.5 transition duration-200 hover:text-coral focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-coral",
              isActive ? "text-editorial-blue" : "text-editorial-blue/80"
            )}
          >
            <span>{item.label}</span>
            {hasDataDot && !isActive && (
              <span
                className="ml-1.5 inline-block w-1.5 h-1.5 rounded-full bg-coral align-middle"
                title="Forensic results available"
              />
            )}
            {isActive && (
              <span
                className="absolute left-1/2 -bottom-1 -translate-x-1/2 w-1.5 h-1.5 rounded-full bg-editorial-blue"
                aria-hidden="true"
              />
            )}
          </Link>
        );
      })}
    </nav>
  );
}

export default NavLinks;
