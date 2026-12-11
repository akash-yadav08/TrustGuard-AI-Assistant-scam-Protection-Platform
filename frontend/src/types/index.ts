export type RiskCategory = "low" | "medium" | "high" | "critical";

export interface User {
  id: number;
  email: string;
  full_name: string;
  role: "user" | "moderator" | "admin";
  created_at: string;
}

export interface Signal {
  id: string;
  label: string;
  weight: number;
  detail: string;
  source: "heuristic" | "threat_intel";
}

export interface IntelResult {
  provider: string;
  status: "clean" | "match" | "not_configured" | "error";
  detail: string;
}

export interface Analysis {
  id: number;
  kind: "message" | "url" | "screenshot";
  risk_score: number;
  risk_category: RiskCategory;
  verdict_basis: "heuristic" | "confirmed_threat_intel";
  confidence: number;
  confidence_label: string;
  uncertainty_note: string;
  signals: Signal[];
  threat_intel: IntelResult[];
  explanation: string;
  ai_explanation: string | null;
  recommendations: string[];
  disclaimer: string;
  created_at: string;
  url?: { normalized: string; scheme: string; host: string; registered_domain: string } | null;
  links?: { url: string; registered_domain: string; signal_count: number; threat_intel: IntelResult[] }[] | null;
  extracted_text?: string | null;
  qr_urls?: string[] | null;
}

export interface AnalysisSummary {
  id: number;
  kind: "message" | "url" | "screenshot";
  input_preview: string;
  risk_score: number;
  risk_category: RiskCategory;
  created_at: string;
}

export interface Page<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
}

export interface DashboardStats {
  total_analyses: number;
  high_risk_detections: number;
  by_category: Record<RiskCategory, number>;
  by_kind: Record<string, number>;
  recent: AnalysisSummary[];
  recent_urls: AnalysisSummary[];
  recent_messages: AnalysisSummary[];
  recommendations: string[];
}

export type ReportTarget = "phone" | "url" | "email" | "social";
export type ReportStatus = "pending" | "verified" | "rejected";

export interface Report {
  id: number;
  target_type: ReportTarget;
  target: string;
  description: string;
  status: ReportStatus;
  report_count: number;
  created_at: string;
  duplicate: boolean;
}
