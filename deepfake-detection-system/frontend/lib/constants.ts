import { IncidentReportSubmission } from "../types/forensics";

export const COLORS = {
  ivory: "#F4EFE6",
  editorialBlue: "#1B4982",
  editorialBlueDeep: "#163E73",
  coral: "#F06A3E",
} as const;

export const PIPELINE_WEIGHTS = {
  STAGE1: 0.25,
  STAGE2: 0.75,
} as const;

export const VERDICT_THRESHOLDS = {
  FAKE: 0.6,
  SUSPICIOUS: 0.4,
} as const;

export const RISK_THRESHOLDS = {
  CRITICAL: 0.8,
  HIGH: 0.6,
  MODERATE: 0.4,
} as const;

export const HIGH_RISK_BAR_THRESHOLD = 0.6;

export const NAV_ITEMS = [
  { href: "/", label: "ANALYZER" },
  { href: "/stage1", label: "STAGE 1 ENGINE" },
  { href: "/xai", label: "XAI STUDIO" },
  { href: "/report", label: "REPORT MEDIA" },
] as const;

export const MAX_FILE_SIZE_MB = Number(
  process.env.NEXT_PUBLIC_MAX_FILE_SIZE_MB || 100
);
export const MAX_FILE_SIZE_BYTES = MAX_FILE_SIZE_MB * 1024 * 1024;

export const ACCEPTED_MEDIA_ACCEPT =
  "image/jpeg,image/png,image/webp,image/gif,image/bmp,image/avif,video/mp4,video/webm,video/quicktime,video/x-msvideo,audio/wav,audio/mpeg,audio/mp4,audio/ogg,audio/flac,audio/aac,image/*,video/*,audio/*";

export const DEFAULT_FASTAPI_URL =
  process.env.NEXT_PUBLIC_FASTAPI_URL || "/api/fastapi";

export const DEFAULT_USE_MOCK =
  process.env.NEXT_PUBLIC_USE_MOCK !== undefined
    ? process.env.NEXT_PUBLIC_USE_MOCK === "true"
    : false;

export const LOCAL_STORAGE_REPORTS_KEY = "veritas_incident_reports_v1";

export const SOURCE_PLATFORMS: IncidentReportSubmission["sourcePlatform"][] = [
  "Instagram",
  "YouTube",
  "WhatsApp",
  "X (Twitter)",
  "Telegram",
  "Other Web URL",
];

export const INCIDENT_CATEGORIES: IncidentReportSubmission["incidentCategory"][] = [
  "Identity Impersonation",
  "Financial / Voice Scam",
  "Political / Election Misinformation",
  "Non-Consensual Deepfake",
  "Brand / Executive Spoofing",
];

export const URGENCY_LEVELS: IncidentReportSubmission["urgency"][] = [
  "Standard",
  "High Priority",
  "Immediate Takedown",
];
