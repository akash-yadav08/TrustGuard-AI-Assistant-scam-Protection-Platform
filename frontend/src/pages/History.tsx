import { useState } from "react";
import { Link } from "react-router-dom";
import { EmptyState, ErrorBanner, PageHeader, Pagination, RiskBadge, Spinner } from "../components/ui";
import { useFetch } from "../hooks/useFetch";
import { analyzeApi } from "../services/api";
import { formatDate } from "../utils/format";

type Tab = "messages" | "urls";

export default function History() {
  const [tab, setTab] = useState<Tab>("messages");
  const [page, setPage] = useState(1);
  const { data, loading, error } = useFetch(
    () => (tab === "messages" ? analyzeApi.messageHistory(page) : analyzeApi.urlHistory(page)),
    [tab, page],
  );

  const tabs: [Tab, string][] = [["messages", "Messages & screenshots"], ["urls", "URLs"]];

  return (
    <>
      <PageHeader title="Analysis history" subtitle="Open any entry to see the full result again." />
      <div role="tablist" aria-label="History type" className="mb-4 flex gap-2">
        {tabs.map(([key, label]) => (
          <button key={key} role="tab" aria-selected={tab === key} className={tab === key ? "btn-primary" : "btn-secondary"}
            onClick={() => { setTab(key); setPage(1); }}>
            {label}
          </button>
        ))}
      </div>

      <ErrorBanner message={error} />
      {loading ? <div className="py-12 text-center"><Spinner label="Loading history" /></div> : data && data.items.length === 0 ? (
        <EmptyState title="No entries yet">Your analyses will be listed here.</EmptyState>
      ) : data && (
        <>
          <ul className="card divide-y divide-line !p-0">
            {data.items.map((i) => (
              <li key={i.id}>
                <Link to={`/app/history/${i.id}`} className="flex items-center justify-between gap-3 px-5 py-3.5 hover:bg-sky/30 dark:hover:bg-white/5">
                  <span className="min-w-0">
                    <span className="block truncate text-sm">{i.input_preview}</span>
                    <span className="text-xs text-muted">{i.kind} · {formatDate(i.created_at)} · score {i.risk_score}</span>
                  </span>
                  <RiskBadge category={i.risk_category} />
                </Link>
              </li>
            ))}
          </ul>
          <Pagination page={page} total={data.total} pageSize={data.page_size} onPage={setPage} />
        </>
      )}
    </>
  );
}
