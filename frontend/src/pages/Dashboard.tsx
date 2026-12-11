import { Link } from "react-router-dom";
import { Bar, BarChart, CartesianGrid, Cell, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { EmptyState, ErrorBanner, PageHeader, RiskBadge, Spinner } from "../components/ui";
import { useTheme } from "../context/ThemeContext";
import { useFetch } from "../hooks/useFetch";
import { dashboardApi } from "../services/api";
import type { AnalysisSummary, RiskCategory } from "../types";
import { RISK_LABEL, formatDate, riskColor } from "../utils/format";

const ORDER: RiskCategory[] = ["low", "medium", "high", "critical"];

function Recent({ title, items, empty }: { title: string; items: AnalysisSummary[]; empty: string }) {
  return (
    <div className="card">
      <h2 className="mb-3 text-base">{title}</h2>
      {items.length === 0 ? <p className="text-sm text-muted">{empty}</p> : (
        <ul className="divide-y divide-line">
          {items.map((i) => (
            <li key={i.id}>
              <Link to={`/app/history/${i.id}`} className="flex items-center justify-between gap-3 py-2.5 hover:opacity-80">
                <span className="min-w-0">
                  <span className="block truncate text-sm">{i.input_preview}</span>
                  <span className="text-xs text-muted">{formatDate(i.created_at)}</span>
                </span>
                <RiskBadge category={i.risk_category} />
              </Link>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

export default function Dashboard() {
  const { dark } = useTheme();
  const { data, loading, error } = useFetch(() => dashboardApi.stats(), []);

  if (loading) return <div className="py-20 text-center"><Spinner label="Loading your dashboard" /></div>;
  if (error || !data) return <ErrorBanner message={error ?? "Could not load the dashboard."} />;

  const pie = ORDER.map((c) => ({ name: RISK_LABEL[c], key: c, value: data.by_category[c] })).filter((d) => d.value > 0);
  const kinds = [
    { name: "Messages", count: data.by_kind.message ?? 0 },
    { name: "URLs", count: data.by_kind.url ?? 0 },
    { name: "Screenshots", count: data.by_kind.screenshot ?? 0 },
  ];
  const axis = dark ? "#a6a6ad" : "#5f5f66";

  return (
    <>
      <PageHeader title="Dashboard" subtitle="Your recent checks and what they found." action={<Link to="/app/message" className="btn-primary">New analysis</Link>} />

      <div className="grid gap-4 sm:grid-cols-3">
        {[
          ["Total analyses", data.total_analyses, "bg-sky"],
          ["High-risk detections", data.high_risk_detections, "bg-amber"],
          ["Low-risk results", data.by_category.low, "bg-mint"],
        ].map(([label, value, bg]) => (
          <div key={label as string} className="card">
            <span className={`inline-block h-2 w-10 rounded-full ${bg}`} aria-hidden="true" />
            <p className="mt-3 font-display text-3xl font-bold">{value}</p>
            <p className="text-sm text-muted">{label}</p>
          </div>
        ))}
      </div>

      {data.total_analyses === 0 ? (
        <div className="mt-6">
          <EmptyState title="Nothing checked yet">Analyse a message, link or screenshot and your results will appear here.</EmptyState>
        </div>
      ) : (
        <div className="mt-6 grid gap-4 lg:grid-cols-2">
          <div className="card">
            <h2 className="mb-2 text-base">Risk distribution</h2>
            <div className="h-56" role="img" aria-label={`Risk distribution: ${ORDER.map((c) => `${data.by_category[c]} ${c}`).join(", ")}`}>
              <ResponsiveContainer>
                <PieChart>
                  <Pie data={pie} dataKey="value" nameKey="name" innerRadius={50} outerRadius={85} stroke={dark ? "#FAF9F6" : "#111111"} strokeWidth={1.5}>
                    {pie.map((d) => <Cell key={d.key} fill={riskColor(d.key, dark)} />)}
                  </Pie>
                  <Tooltip />
                </PieChart>
              </ResponsiveContainer>
            </div>
            <ul className="mt-2 flex flex-wrap gap-x-4 gap-y-1 text-xs">
              {ORDER.map((c) => (
                <li key={c} className="flex items-center gap-1.5">
                  <span className="inline-block h-3 w-3 rounded-sm border border-ink" style={{ background: riskColor(c, dark) }} aria-hidden="true" />
                  {RISK_LABEL[c]}: <strong>{data.by_category[c]}</strong>
                </li>
              ))}
            </ul>
          </div>

          <div className="card">
            <h2 className="mb-2 text-base">What you checked</h2>
            <div className="h-56" role="img" aria-label={kinds.map((k) => `${k.count} ${k.name}`).join(", ")}>
              <ResponsiveContainer>
                <BarChart data={kinds}>
                  <CartesianGrid strokeDasharray="3 3" stroke={dark ? "#2e2e33" : "#e4e2dc"} />
                  <XAxis dataKey="name" tick={{ fill: axis, fontSize: 12 }} />
                  <YAxis allowDecimals={false} tick={{ fill: axis, fontSize: 12 }} />
                  <Tooltip cursor={{ fill: "rgba(159,143,232,.15)" }} />
                  <Bar dataKey="count" fill="#9F8FE8" stroke={dark ? "#FAF9F6" : "#111111"} radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>
      )}

      <div className="mt-4 grid gap-4 lg:grid-cols-2">
        <Recent title="Recent message scans" items={data.recent_messages} empty="No message scans yet." />
        <Recent title="Recent URL scans" items={data.recent_urls} empty="No URL scans yet." />
      </div>

      <div className="card mt-4 bg-grad-soft text-[#111]">
        <h2 className="mb-3 text-base">Security recommendations</h2>
        <ul className="list-disc space-y-1.5 pl-5 text-sm">
          {data.recommendations.map((r) => <li key={r}>{r}</li>)}
        </ul>
      </div>
    </>
  );
}
