import type { ReactNode } from "react";
import { Link } from "react-router-dom";
import ThemeToggle from "./ThemeToggle";
import { Hex, Logo } from "./ui";

export default function AuthShell({ title, subtitle, children, footer }: {
  title: string; subtitle?: string; children: ReactNode; footer?: ReactNode;
}) {
  return (
    <div className="grid min-h-screen lg:grid-cols-2">
      <div className="flex flex-col px-5 py-6 sm:px-10">
        <div className="flex items-center justify-between">
          <Link to="/" aria-label="TrustGuard home"><Logo /></Link>
          <ThemeToggle />
        </div>
        <main className="mx-auto flex w-full max-w-sm flex-1 flex-col justify-center py-10">
          <h1 className="text-2xl">{title}</h1>
          {subtitle && <p className="mt-1 text-sm text-muted">{subtitle}</p>}
          <div className="mt-6">{children}</div>
          {footer && <p className="mt-6 text-sm text-muted">{footer}</p>}
        </main>
      </div>
      <aside className="relative hidden overflow-hidden bg-grad-card lg:block" aria-hidden="true">
        <Hex className="absolute left-16 top-20 h-28 w-28" fill="#93E6CF" />
        <Hex className="absolute right-24 top-40 h-20 w-20" fill="#D8E7FB" />
        <Hex className="absolute bottom-32 left-32 h-24 w-24" fill="#7FE3F4" />
        <Hex className="absolute bottom-16 right-16 h-36 w-36" fill="#B9A9F3" />
        <p className="absolute inset-x-12 top-1/2 -translate-y-1/2 font-display text-3xl font-bold leading-snug text-[#111]">
          Check before you click.<br />Verify before you pay.
        </p>
      </aside>
    </div>
  );
}
