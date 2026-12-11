import type { Analysis, IntelResult } from "../types";
import { useTheme } from "../context/ThemeContext";
import { RISK_LABEL, formatDate, riskColor } from "../utils/format";
import { RiskBadge } from "./ui";

function ScoreRing({ score, category }: { score: number; category: Analysis["risk_category"] }) {
  const { dark } = useTheme();
  const r = 42;
  const c = 2 * Math.PI * r;
  return (
    <svg viewBox="0 0 100 100" className="h-28 w-28 shrink-0" role="img" aria-label={`Risk score ${score} out of 100, ${RISK_LABEL[category]}`}>
      <circle cx="50" cy="50" r={r} fill="none" stroke="currentColor" strokeOpacity=".12" strokeWidth="10" />
      <circle cx="50" cy="50" r={r} fill="none" stroke={riskColor(category, dark)} strokeWidth="10" strokeLinecap="round"
        strokeDasharray={`${(score / 100) * c} ${c}`} transform="rotate(-90 50 50)" />
      <text x="50" y="54" textAnchor="middle" fontSize="26" fontWeight="700" fill="currentColor" fontFamily="'Space Mono', monospace">{score}</text>
      <text x="50" y="68" textAnchor="middle" fontSize="8" fill="currentColor" opacity=".6">out of 100</text>
    </svg>
  );
}

const INTEL_LABEL: Record<IntelResult["status"], string> = {
  clean: "Not listed",
  match: "Listed as a threat",
  not_configured: "Not checked",
  error: "Lookup failed",
};

export default function AnalysisResult({ a }: { a: Analysis }) {
  const confirmed = a.verdict_basis === "confirmed_threat_intel";
  return (
    <section aria-label="Analysis result" className="space-y-4">
      <div className="card">
        <div className="flex flex-wrap items-center gap-5">
          <ScoreRing score={a.risk_score} category={a.risk_category} />
          <div className="min-w-0 flex-1">
            <div className="flex flex-wrap items-center gap-2">
              <RiskBadge category={a.risk_category} />
              <span className={`chip ${confirmed ? "border-ink bg-ink text-paper" : "bg-sky/50 dark:bg-white/10"}`}>
                {confirmed ? "Confirmed by threat intelligence" : "Heuristic estimate, not confirmed"}
              </span>
            </div>
            <p className="mt-3 text-sm">{a.explanation}</p>
            <p className="mt-2 text-xs text-muted">
              Confidence: <strong>{a.confidence_label}</strong> ({Math.round(a.confidence * 100)}%). {a.uncertainty_note}
            </p>
            {a.url && <p className="mt-2 break-all text-xs text-muted">Checked: <code>{a.url.normalized}</code></p>}
          </div>
        </div>
        {a.ai_explanation && (
          <div className="mt-4 rounded-md bg-grad-soft p-4 text-sm text-[#111]">
            <p className="mb-1 font-display text-xs font-bold uppercase">AI-generated explanation</p>
            {a.ai_explanation}
          </div>
        )}
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <div className="card">
          <h2 className="mb-3 text-base">Warning signs</h2>
          {a.signals.length === 0 ? (
            <p className="text-sm text-muted">No warning signs were detected. That does not prove it is safe.</p>
          ) : (
            <ul className="space-y-3">
              {a.signals.map((s, i) => (
                <li key={`${s.id}-${i}`} className="text-sm">
                  <div className="flex items-center justify-between gap-3">
                    <span className="font-medium">{s.label}</span>
                    <span className="chip shrink-0">{s.source === "threat_intel" ? "confirmed" : "heuristic"}</span>
                  </div>
                  <div className="mt-1.5 h-1.5 overflow-hidden rounded-full bg-line" aria-hidden="true">
                    <div className="h-full rounded-full bg-violet" style={{ width: `${Math.round(s.weight * 100)}%` }} />
                  </div>
                  <p className="mt-1.5 text-xs text-muted">{s.detail}</p>
                </li>
              ))}
            </ul>
          )}
        </div>

        <div className="space-y-4">
          <div className="card">
            <h2 className="mb-3 text-base">Recommended actions</h2>
            <ol className="list-decimal space-y-2 pl-5 text-sm">
              {a.recommendations.map((r) => <li key={r}>{r}</li>)}
            </ol>
          </div>

          <div className="card">
            <h2 className="mb-3 text-base">Threat-intelligence check</h2>
            {a.threat_intel.length === 0 ? (
              <p className="text-sm text-muted">No links were found to check.</p>
            ) : (
              <ul className="space-y-2 text-sm">
                {a.threat_intel.map((t, i) => (
                  <li key={i}>
                    <span className="font-medium">{t.provider}:</span> {INTEL_LABEL[t.status]}
                    <span className="block text-xs text-muted">{t.detail}</span>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </div>
      </div>

      {a.links && a.links.length > 0 && (
        <div className="card">
          <h2 className="mb-3 text-base">Links found</h2>
          <ul className="space-y-1 text-sm">
            {a.links.map((l) => (
              <li key={l.url} className="break-all"><code>{l.url}</code> <span className="text-muted">({l.signal_count} signal{l.signal_count === 1 ? "" : "s"})</span></li>
            ))}
          </ul>
          <p className="mt-2 text-xs text-muted">Links are analysed statically. TrustGuard never opens them.</p>
        </div>
      )}

      {a.extracted_text && (
        <details className="card">
          <summary className="cursor-pointer font-display text-sm font-bold">Text read from the image (check it is accurate)</summary>
          <pre className="mt-3 max-h-64 overflow-auto whitespace-pre-wrap break-words text-xs">{a.extracted_text}</pre>
          {a.qr_urls && a.qr_urls.length > 0 && <p className="mt-2 text-xs text-muted">QR codes found: {a.qr_urls.join(", ")}</p>}
        </details>
      )}

      <p className="text-xs text-muted">{a.disclaimer} · Analysed {formatDate(a.created_at)}</p>
    </section>
  );
}
