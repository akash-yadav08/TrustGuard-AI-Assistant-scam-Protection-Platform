import { FormEvent, useState } from "react";
import { EmptyState, ErrorBanner, PageHeader, Pagination, Spinner } from "../components/ui";
import { useAuth } from "../context/AuthContext";
import { useFetch } from "../hooks/useFetch";
import { useRun } from "../hooks/useRun";
import { reportsApi } from "../services/api";
import type { Report, ReportStatus, ReportTarget } from "../types";
import { errorMessage, formatDate } from "../utils/format";

const TYPES: Record<ReportTarget, string> = { phone: "Phone number", url: "URL", email: "Email address", social: "Social media account" };
const STATUS_CLASS: Record<ReportStatus, string> = { pending: "bg-sky text-[#111]", verified: "bg-mint text-[#111]", rejected: "bg-amber text-[#111]" };

export default function Reports() {
  const { user } = useAuth();
  const isMod = user?.role === "moderator" || user?.role === "admin";
  const [type, setType] = useState<ReportTarget>("phone");
  const [value, setValue] = useState("");
  const [desc, setDesc] = useState("");
  const [filter, setFilter] = useState<ReportTarget | "">("");
  const [statusFilter, setStatusFilter] = useState<ReportStatus | "">("");
  const [page, setPage] = useState(1);
  const [actionError, setActionError] = useState<string | null>(null);
  const create = useRun<Report>();
  const list = useFetch(() => reportsApi.list(page, filter, statusFilter), [page, filter, statusFilter]);

  async function submit(e: FormEvent) {
    e.preventDefault();
    await create.run(() => reportsApi.create(type, value, desc));
    setValue(""); setDesc("");
    list.reload();
  }

  async function moderate(id: number, status: ReportStatus) {
    setActionError(null);
    try { await reportsApi.setStatus(id, status); list.reload(); } catch (e) { setActionError(errorMessage(e)); }
  }

  return (
    <>
      <PageHeader title="Community reports" subtitle="Help others by reporting scam numbers, links, emails and accounts. Phone numbers and emails are partly hidden in the public list, and your identity is never shown." />

      <form onSubmit={submit} className="card space-y-4">
        <div className="grid gap-4 sm:grid-cols-[200px_1fr]">
          <div>
            <label htmlFor="rtype" className="label">What are you reporting?</label>
            <select id="rtype" className="input" value={type} onChange={(e) => setType(e.target.value as ReportTarget)}>
              {Object.entries(TYPES).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
            </select>
          </div>
          <div>
            <label htmlFor="rvalue" className="label">{TYPES[type]}</label>
            <input id="rvalue" className="input" value={value} onChange={(e) => setValue(e.target.value)} autoComplete="off" />
          </div>
        </div>
        <div>
          <label htmlFor="rdesc" className="label">What happened? (optional)</label>
          <textarea id="rdesc" className="input min-h-20" maxLength={1000} value={desc} onChange={(e) => setDesc(e.target.value)}
            placeholder="Do not include your own personal or financial details." />
        </div>
        <ErrorBanner message={create.error} />
        {create.result && (
          <p role="status" className="rounded-md bg-mint/40 px-4 py-3 text-sm">
            {create.result.duplicate ? `Thanks. This was already reported; it now has ${create.result.report_count} report(s).` : "Thanks. Your report was submitted for review."}
          </p>
        )}
        <button className="btn-primary" disabled={create.loading || value.trim().length < 3}>{create.loading ? <Spinner label="Submitting" /> : "Submit report"}</button>
      </form>

      <div className="mt-8 flex flex-wrap items-end justify-between gap-3">
        <h2 className="text-lg">Reported items</h2>
        <div className="flex gap-2">
          <label className="sr-only" htmlFor="ftype">Filter by type</label>
          <select id="ftype" className="input !w-auto" value={filter} onChange={(e) => { setFilter(e.target.value as ReportTarget | ""); setPage(1); }}>
            <option value="">All types</option>
            {Object.entries(TYPES).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
          </select>
          <label className="sr-only" htmlFor="fstatus">Filter by status</label>
          <select id="fstatus" className="input !w-auto" value={statusFilter} onChange={(e) => { setStatusFilter(e.target.value as ReportStatus | ""); setPage(1); }}>
            <option value="">Any status</option>
            <option value="pending">Pending</option>
            <option value="verified">Verified</option>
            {isMod && <option value="rejected">Rejected</option>}
          </select>
        </div>
      </div>

      <div className="mt-3 space-y-3" aria-live="polite">
        <ErrorBanner message={list.error ?? actionError} />
        {list.loading ? <Spinner label="Loading reports" /> : list.data && list.data.items.length === 0 ? (
          <EmptyState title="No reports found" />
        ) : list.data && (
          <>
            <ul className="space-y-3">
              {list.data.items.map((r) => (
                <li key={r.id} className="card">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="min-w-0">
                      <p className="break-all font-display text-sm font-bold">{r.target}</p>
                      <p className="text-xs text-muted">{TYPES[r.target_type]} · {r.report_count} report{r.report_count === 1 ? "" : "s"} · {formatDate(r.created_at)}</p>
                    </div>
                    <span className={`rounded-full px-3 py-1 font-display text-xs font-bold capitalize ${STATUS_CLASS[r.status]}`}>{r.status}</span>
                  </div>
                  {r.description && <p className="mt-2 text-sm">{r.description}</p>}
                  {isMod && (
                    <div className="mt-3 flex gap-2">
                      <button className="btn-secondary" disabled={r.status === "verified"} onClick={() => moderate(r.id, "verified")}>Verify</button>
                      <button className="btn-secondary" disabled={r.status === "rejected"} onClick={() => moderate(r.id, "rejected")}>Reject</button>
                    </div>
                  )}
                </li>
              ))}
            </ul>
            <Pagination page={page} total={list.data.total} pageSize={list.data.page_size} onPage={setPage} />
          </>
        )}
      </div>
    </>
  );
}
