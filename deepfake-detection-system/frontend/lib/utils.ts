import { clsx, type ClassValue } from "clsx";

export function cn(...inputs: ClassValue[]): string {
  return clsx(inputs);
}

export function formatPercent(score: number): string {
  const clamped = Math.max(0, Math.min(1, score));
  return `${Math.round(clamped * 100)}%`;
}

export function shortHash(sha256: string, length = 18): string {
  if (!sha256) return "N/A";
  return sha256.length > length ? `${sha256.slice(0, length)}...` : sha256;
}

export function generateIncidentId(): string {
  const randomDigits = Math.floor(100000 + Math.random() * 900000);
  return `INC-${randomDigits}`;
}

export function isValidEmail(email: string): boolean {
  const trimmed = email.trim();
  return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(trimmed);
}

export function isValidHttpUrl(value: string): boolean {
  try {
    const parsed = new URL(value.trim());
    return parsed.protocol === "http:" || parsed.protocol === "https:";
  } catch {
    return false;
  }
}
