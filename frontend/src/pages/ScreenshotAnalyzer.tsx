import { ChangeEvent, DragEvent, FormEvent, useEffect, useState } from "react";
import AnalysisResult from "../components/AnalysisResult";
import { ErrorBanner, PageHeader, Spinner } from "../components/ui";
import { useRun } from "../hooks/useRun";
import { analyzeApi } from "../services/api";
import type { Analysis } from "../types";

const MAX_MB = 5;
const OK = ["image/png", "image/jpeg", "image/webp"];

export default function ScreenshotAnalyzer() {
  const [file, setFile] = useState<File | null>(null);
  const [preview, setPreview] = useState<string | null>(null);
  const [localError, setLocalError] = useState<string | null>(null);
  const [dragging, setDragging] = useState(false);
  const { loading, error, result, run } = useRun<Analysis>();

  useEffect(() => {
    if (!file) { setPreview(null); return; }
    const url = URL.createObjectURL(file);
    setPreview(url);
    return () => URL.revokeObjectURL(url);
  }, [file]);

  function pick(f: File | undefined) {
    setLocalError(null);
    if (!f) return;
    if (!OK.includes(f.type)) return setLocalError("Please choose a PNG, JPEG or WEBP image.");
    if (f.size > MAX_MB * 1024 * 1024) return setLocalError(`The image is larger than ${MAX_MB} MB.`);
    setFile(f);
  }

  const onDrop = (e: DragEvent) => { e.preventDefault(); setDragging(false); pick(e.dataTransfer.files[0]); };
  const submit = (e: FormEvent) => { e.preventDefault(); if (file) run(() => analyzeApi.screenshot(file)); };

  return (
    <>
      <PageHeader title="Screenshot analyzer" subtitle="Upload a screenshot of a chat, SMS or email. We read the text (and any QR code) and analyse it. The image is processed in memory and not kept by default." />
      <form onSubmit={submit} className="card space-y-4">
        <label
          htmlFor="shot"
          onDragOver={(e) => { e.preventDefault(); setDragging(true); }}
          onDragLeave={() => setDragging(false)}
          onDrop={onDrop}
          className={`flex cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed px-4 py-10 text-center transition ${dragging ? "border-violet bg-lavender/20" : "border-line hover:border-ink"}`}
        >
          <span className="font-display font-bold">{file ? file.name : "Drop an image here or click to choose"}</span>
          <span className="mt-1 text-xs text-muted">PNG, JPEG or WEBP, up to {MAX_MB} MB</span>
          <input id="shot" type="file" accept={OK.join(",")} className="sr-only" onChange={(e: ChangeEvent<HTMLInputElement>) => pick(e.target.files?.[0])} />
        </label>
        {preview && <img src={preview} alt="Selected screenshot preview" className="max-h-64 rounded-md border border-line object-contain" />}
        <ErrorBanner message={localError} />
        <button className="btn-primary" disabled={!file || loading}>{loading ? <Spinner label="Reading and analysing" /> : "Analyse screenshot"}</button>
      </form>
      <div className="mt-6 space-y-4" aria-live="polite">
        <ErrorBanner message={error} />
        {result && <AnalysisResult a={result} />}
      </div>
    </>
  );
}
