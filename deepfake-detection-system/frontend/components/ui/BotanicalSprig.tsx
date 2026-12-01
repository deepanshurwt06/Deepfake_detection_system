import React from "react";
import { cn } from "../../lib/utils";

export interface BotanicalSprigProps {
  className?: string;
}

export function BotanicalSprig({ className }: BotanicalSprigProps) {
  return (
    <svg
      viewBox="0 0 220 340"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      aria-hidden="true"
      className={cn(
        "hidden lg:block pointer-events-none select-none",
        className
      )}
    >
      {/* Main arching botanical stems */}
      <path
        d="M115 330 C112 250, 96 180, 62 92"
        stroke="#F06A3E"
        strokeWidth="2.5"
        strokeLinecap="round"
      />
      <path
        d="M108 265 C132 215, 158 175, 182 118"
        stroke="#F06A3E"
        strokeWidth="2"
        strokeLinecap="round"
      />
      <path
        d="M92 195 C64 172, 42 152, 24 122"
        stroke="#F06A3E"
        strokeWidth="1.8"
        strokeLinecap="round"
      />
      {/* Leaves */}
      <path
        d="M106 240 C85 232, 74 216, 86 205 C100 212, 108 226, 106 240 Z"
        fill="#F06A3E"
        fillOpacity="0.85"
      />
      <path
        d="M136 205 C154 196, 168 204, 160 220 C146 220, 138 214, 136 205 Z"
        fill="#F06A3E"
        fillOpacity="0.85"
      />
      {/* Coral blossoms */}
      <g transform="translate(58, 78)">
        <circle cx="0" cy="-12" r="11" fill="#F06A3E" />
        <circle cx="12" cy="-3" r="11" fill="#F06A3E" fillOpacity="0.92" />
        <circle cx="7" cy="11" r="11" fill="#F06A3E" />
        <circle cx="-8" cy="11" r="11" fill="#F06A3E" fillOpacity="0.92" />
        <circle cx="-12" cy="-3" r="11" fill="#F06A3E" />
        <circle cx="0" cy="0" r="6" fill="#F4EFE6" />
      </g>
      <g transform="translate(182, 108) scale(0.85)">
        <circle cx="0" cy="-11" r="10" fill="#F06A3E" />
        <circle cx="11" cy="-2" r="10" fill="#F06A3E" fillOpacity="0.9" />
        <circle cx="6" cy="10" r="10" fill="#F06A3E" />
        <circle cx="-7" cy="10" r="10" fill="#F06A3E" fillOpacity="0.9" />
        <circle cx="-11" cy="-2" r="10" fill="#F06A3E" />
        <circle cx="0" cy="0" r="5" fill="#1B4982" />
      </g>
      <g transform="translate(24, 114) scale(0.75)">
        <circle cx="0" cy="-10" r="9" fill="#F06A3E" />
        <circle cx="10" cy="0" r="9" fill="#F06A3E" />
        <circle cx="0" cy="10" r="9" fill="#F06A3E" />
        <circle cx="-10" cy="0" r="9" fill="#F06A3E" />
        <circle cx="0" cy="0" r="4.5" fill="#F4EFE6" />
      </g>
      <circle cx="136" cy="142" r="7" fill="#F06A3E" />
      <circle cx="94" cy="134" r="5.5" fill="#F06A3E" />
    </svg>
  );
}

export default BotanicalSprig;
