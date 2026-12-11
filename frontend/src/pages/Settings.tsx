import { useNavigate } from "react-router-dom";
import { PageHeader } from "../components/ui";
import { useAuth } from "../context/AuthContext";
import { ThemePref, useTheme } from "../context/ThemeContext";
import { formatDate } from "../utils/format";

const THEMES: [ThemePref, string][] = [["system", "Match my device"], ["light", "Light"], ["dark", "Dark"]];

export default function Settings() {
  const { user, logout } = useAuth();
  const { pref, setPref } = useTheme();
  const navigate = useNavigate();
  if (!user) return null;

  return (
    <>
      <PageHeader title="Settings" />
      <div className="space-y-4">
        <section className="card" aria-labelledby="profile-h">
          <h2 id="profile-h" className="mb-3 text-base">Profile</h2>
          <dl className="grid gap-x-6 gap-y-2 text-sm sm:grid-cols-[140px_1fr]">
            <dt className="text-muted">Name</dt><dd>{user.full_name || "Not set"}</dd>
            <dt className="text-muted">Email</dt><dd className="break-all">{user.email}</dd>
            <dt className="text-muted">Role</dt><dd className="capitalize">{user.role}</dd>
            <dt className="text-muted">Member since</dt><dd>{formatDate(user.created_at)}</dd>
          </dl>
        </section>

        <fieldset className="card">
          <legend className="px-1 font-display text-base font-bold">Appearance</legend>
          <div className="mt-2 flex flex-wrap gap-4">
            {THEMES.map(([v, label]) => (
              <label key={v} className="flex cursor-pointer items-center gap-2 text-sm">
                <input type="radio" name="theme" checked={pref === v} onChange={() => setPref(v)} className="accent-violet" />
                {label}
              </label>
            ))}
          </div>
        </fieldset>

        <section className="card" aria-labelledby="privacy-h">
          <h2 id="privacy-h" className="mb-2 text-base">Your data</h2>
          <p className="text-sm text-muted">
            For each analysis we keep a short preview of what you submitted, the score and the explanation, so you can revisit it.
            We do not keep the full message text or the screenshot by default.
          </p>
        </section>

        <button className="btn-secondary" onClick={async () => { await logout(); navigate("/"); }}>Sign out</button>
      </div>
    </>
  );
}
