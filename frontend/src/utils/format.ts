import axios from "axios";
import type { RiskCategory } from "../types";

export function formatDate(iso: string): string {
  return new Date(iso).toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" });
}

/** Turns an Axios/FastAPI error into a message safe to show to the user. */
export function errorMessage(err: unknown): string {
  if (axios.isAxiosError(err)) {
    if (!err.response) return "Cannot reach the server. Check your connection and try again.";
    const detail = err.response.data?.detail;
    if (typeof detail === "string") return detail;
    if (Array.isArray(detail) && detail.length) {
      return detail.map((d: { msg?: string }) => (d.msg ?? "Invalid input").replace(/^Value error, /, "")).join(". ");
    }
    if (err.response.status === 429) return "Too many requests. Please wait a moment.";
    if (err.response.status >= 500) return "Something went wrong on our side. Please try again.";
  }
  return "Something went wrong. Please try again.";
}

export const RISK_LABEL: Record<RiskCategory, string> = {
  low: "Low risk",
  medium: "Medium risk",
  high: "High risk",
  critical: "Critical risk",
};

/** Hex values for charts/SVG (CSS variables do not resolve in SVG presentation attributes). */
export function riskColor(cat: RiskCategory, dark: boolean): string {
  return { low: "#93E6CF", medium: "#B9A9F3", high: "#F7A64A", critical: dark ? "#FAF9F6" : "#111111" }[cat];
}
