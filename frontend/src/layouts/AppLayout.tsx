import { useEffect, useState } from "react";
import { NavLink, Outlet, useLocation, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import ThemeToggle from "../components/ThemeToggle";
import { Logo } from "../components/ui";

const NAV = [
  { to: "/app", label: "Dashboard", end: true },
  { to: "/app/message", label: "Message analyzer" },
  { to: "/app/url", label: "URL scanner" },
  { to: "/app/screenshot", label: "Screenshot analyzer" },
  { to: "/app/history", label: "Analysis history" },
  { to: "/app/reports", label: "Community reports" },
  { to: "/app/settings", label: "Settings" },
];

export default function AppLayout() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [open, setOpen] = useState(false);

  useEffect(() => setOpen(false), [location.pathname]);

  const nav = (
    <nav aria-label="Main" className="flex flex-col gap-1">
      {NAV.map((n) => (
        <NavLink
          key={n.to}
          to={n.to}
          end={n.end}
          className={({ isActive }) =>
            `rounded-md px-3 py-2.5 font-display text-xs font-bold uppercase tracking-wide transition ${
              isActive ? "bg-ink text-paper" : "text-ink hover:bg-sky/50 dark:hover:bg-white/10"
            }`
          }
        >
          {n.label}
        </NavLink>
      ))}
    </nav>
  );

  return (
    <div className="min-h-screen lg:grid lg:grid-cols-[250px_1fr]">
      <a href="#main" className="sr-only focus:not-sr-only focus:absolute focus:left-2 focus:top-2 focus:z-50 focus:rounded focus:bg-ink focus:px-3 focus:py-2 focus:text-paper">
        Skip to content
      </a>

      <aside className="hidden border-r border-line bg-surface p-4 lg:flex lg:flex-col">
        <Logo className="mb-6 px-2" />
        {nav}
        <div className="mt-auto space-y-3 pt-6">
          <p className="truncate px-2 text-xs text-muted" title={user?.email}>{user?.email}</p>
          <button className="btn-secondary w-full" onClick={async () => { await logout(); navigate("/"); }}>Sign out</button>
        </div>
      </aside>

      <div className="flex min-w-0 flex-col">
        <header className="sticky top-0 z-30 flex items-center justify-between border-b border-line bg-paper/90 px-4 py-3 backdrop-blur lg:justify-end">
          <button className="btn-secondary lg:hidden" aria-expanded={open} aria-controls="mobile-nav" onClick={() => setOpen((o) => !o)}>
            {open ? "Close" : "Menu"}
          </button>
          <ThemeToggle />
        </header>

        {open && (
          <div id="mobile-nav" className="border-b border-line bg-surface p-4 lg:hidden">
            {nav}
            <button className="btn-secondary mt-3 w-full" onClick={async () => { await logout(); navigate("/"); }}>Sign out</button>
          </div>
        )}

        <main id="main" className="mx-auto w-full max-w-5xl flex-1 px-4 py-6 sm:px-6 sm:py-8">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
