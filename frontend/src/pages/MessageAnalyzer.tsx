import { FormEvent, useState } from "react";
import AnalysisResult from "../components/AnalysisResult";
import { ErrorBanner, PageHeader, Spinner } from "../components/ui";
import { useRun } from "../hooks/useRun";
import { analyzeApi } from "../services/api";
import type { Analysis } from "../types";

const MAX = 10_000;

export default function MessageAnalyzer() {
  const [text, setText] = useState("");
  const { loading, error, result, run } = useRun<Analysis>();

  function submit(e: FormEvent) {
    e.preventDefault();
    run(() => analyzeApi.message(text));
  }

  return (
    <>
      <PageHeader title="Message analyzer" subtitle="Paste a suspicious SMS, WhatsApp message or email. Links inside it are checked too, but never opened." />
      <form onSubmit={submit} className="card space-y-3">
        <label htmlFor="msg" className="label">Message text</label>
        <textarea id="msg" className="input min-h-40 resize-y" maxLength={MAX} value={text} onChange={(e) => setText(e.target.value)}
          placeholder="Paste the message here…" aria-describedby="msg-count" />
        <div className="flex flex-wrap items-center justify-between gap-3">
          <span id="msg-count" className="text-xs text-muted">{text.length.toLocaleString()} / {MAX.toLocaleString()} characters</span>
          <button className="btn-primary" disabled={loading || text.trim().length < 5}>{loading ? <Spinner label="Analysing" /> : "Analyse message"}</button>
        </div>
      </form>
      <div className="mt-6 space-y-4" aria-live="polite">
        <ErrorBanner message={error} />
        {result && <AnalysisResult a={result} />}
      </div>
    </>
  );
}
