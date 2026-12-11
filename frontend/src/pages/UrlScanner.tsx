import { FormEvent, useState } from "react";
import AnalysisResult from "../components/AnalysisResult";
import Field from "../components/Field";
import { ErrorBanner, PageHeader, Spinner } from "../components/ui";
import { useRun } from "../hooks/useRun";
import { analyzeApi } from "../services/api";
import type { Analysis } from "../types";

export default function UrlScanner() {
  const [url, setUrl] = useState("");
  const { loading, error, result, run } = useRun<Analysis>();

  function submit(e: FormEvent) {
    e.preventDefault();
    run(() => analyzeApi.url(url.trim()));
  }

  return (
    <>
      <PageHeader title="URL scanner" subtitle="Paste a link you are unsure about. We inspect the address and check reputation services. We never visit the page." />
      <form onSubmit={submit} className="card space-y-4">
        <Field label="Link" type="text" inputMode="url" autoComplete="off" spellCheck={false} placeholder="https://example.com/login"
          value={url} onChange={(e) => setUrl(e.target.value)} />
        <button className="btn-primary" disabled={loading || url.trim().length < 3}>{loading ? <Spinner label="Scanning" /> : "Scan link"}</button>
      </form>
      <div className="mt-6 space-y-4" aria-live="polite">
        <ErrorBanner message={error} />
        {result && <AnalysisResult a={result} />}
      </div>
    </>
  );
}
