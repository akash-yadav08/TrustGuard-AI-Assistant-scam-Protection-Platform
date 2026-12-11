import { Link } from "react-router-dom";
import ThemeToggle from "../components/ThemeToggle";
import { Hex, Logo } from "../components/ui";
import { useAuth } from "../context/AuthContext";

const FEATURES = [
  { fill: "#93E6CF", title: "Message analyzer", text: "Paste a WhatsApp, SMS or email text. See urgency tricks, OTP requests and fake KYC patterns explained in plain words." },
  { fill: "#B9A9F3", title: "URL scanner", text: "Static checks on the address itself, plus a reputation lookup. The link is never opened from our servers." },
  { fill: "#7FE3F4", title: "Screenshot analyzer", text: "Upload a screenshot. We read the text and any QR code, then run the same checks." },
  { fill: "#A9BBF9", title: "Explainable scores", text: "Every score lists the warning signs behind it, with how confident we are and what we could not check." },
  { fill: "#D8E7FB", title: "Community reports", text: "Report suspicious numbers, links, emails and accounts. Duplicates merge, moderators verify, personal data is masked." },
  { fill: "#F7A64A", title: "Your history", text: "A dashboard of what you checked and how risky it looked, with advice that fits your results." },
];

export default function Landing() {
  const { user } = useAuth();
  const cta = user ? "/app" : "/register";
  return (
    <div className="min-h-screen">
      <header className="mx-auto flex max-w-6xl items-center justify-between px-5 py-5">
        <Logo />
        <nav className="flex items-center gap-2" aria-label="Account">
          <ThemeToggle />
          {user ? (
            <Link to="/app" className="btn-primary">Open app</Link>
          ) : (
            <>
              <Link to="/login" className="btn-ghost hidden sm:inline-flex">Sign in</Link>
              <Link to="/register" className="btn-primary">Create free account</Link>
            </>
          )}
        </nav>
      </header>

      <main>
        <section className="mx-auto grid max-w-6xl items-center gap-10 px-5 pb-16 pt-8 lg:grid-cols-2 lg:pt-16">
          <div>
            <h1 className="text-4xl leading-tight sm:text-5xl">Check it first.<br />Then decide.</h1>
            <p className="mt-5 max-w-lg text-base text-muted">
              TrustGuard helps you spot phishing links, fake job offers, KYC scams and pressure messages
              before you click, reply or pay. It explains <em>why</em> something looks risky and is honest about what it cannot know.
            </p>
            <div className="mt-8 flex flex-wrap gap-3">
              <Link to={cta} className="btn-primary">{user ? "Open the app" : "Create your free account"}</Link>
              <a href="#how" className="btn-secondary">How it works</a>
            </div>
          </div>

          <div className="rounded-2xl bg-grad-card p-5 sm:p-8" aria-label="Example of a result card">
            <div className="rounded-xl bg-paper p-5 text-[#111] shadow-sm" style={{ background: "#FAF9F6" }}>
              <p className="font-display text-xs font-bold uppercase text-[#5f5f66]">Example result</p>
              <div className="mt-3 flex items-center gap-3">
                <span className="rounded-full bg-amber px-3 py-1 font-display text-xs font-bold">◆ High risk · 78</span>
                <span className="rounded-full border border-[#e4e2dc] px-2.5 py-0.5 text-xs">Heuristic estimate</span>
              </div>
              <ul className="mt-4 space-y-2 text-sm">
                {["Asks you to share an OTP", "Threatens account suspension today", "Link imitates a bank but is not its domain"].map((t) => (
                  <li key={t} className="flex items-start gap-2"><Hex className="mt-0.5 h-4 w-4 shrink-0" fill="#B9A9F3" />{t}</li>
                ))}
              </ul>
              <p className="mt-4 text-xs text-[#5f5f66]">Not confirmed by a threat database. Verify through the bank's official app.</p>
            </div>
          </div>
        </section>

        <section id="how" className="mx-auto max-w-6xl px-5 py-12">
          <h2 className="text-2xl sm:text-3xl">Everything in one place</h2>
          <div className="mt-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {FEATURES.map((f) => (
              <article key={f.title} className="card">
                <Hex className="h-10 w-10" fill={f.fill} />
                <h3 className="mt-4 text-base">{f.title}</h3>
                <p className="mt-2 text-sm text-muted">{f.text}</p>
              </article>
            ))}
          </div>
        </section>

        <section className="mx-auto max-w-6xl px-5 py-12">
          <div className="rounded-2xl bg-grad-soft p-6 text-[#111] sm:p-10">
            <h2 className="text-2xl sm:text-3xl">Honest by design</h2>
            <div className="mt-6 grid gap-6 sm:grid-cols-3">
              {[
                ["Confirmed vs. estimated", "A match in a threat database is labelled differently from a pattern-based estimate. We never call an unverified message \"definitely a scam\"."],
                ["We never open your links", "URLs are analysed as text and checked against reputation services. Nothing is fetched from the suspicious site."],
                ["Privacy first", "We keep a short preview and the result, not the full message or the screenshot, unless you run your own storage."],
              ].map(([t, d]) => (
                <div key={t}><h3 className="text-base">{t}</h3><p className="mt-2 text-sm">{d}</p></div>
              ))}
            </div>
          </div>
        </section>
      </main>

      <footer className="mx-auto max-w-6xl border-t border-line px-5 py-8 text-sm text-muted">
        TrustGuard gives risk estimates, not legal or financial advice. If you have already lost money, contact your bank straight away
        and report it to your national cybercrime service.
      </footer>
    </div>
  );
}
