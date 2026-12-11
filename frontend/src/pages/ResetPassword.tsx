import { FormEvent, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import AuthShell from "../components/AuthShell";
import Field from "../components/Field";
import { ErrorBanner, Spinner } from "../components/ui";
import { authApi } from "../services/api";
import { errorMessage } from "../utils/format";

export default function ResetPassword() {
  const token = useSearchParams()[0].get("token") ?? "";
  const [password, setPassword] = useState("");
  const [done, setDone] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function submit(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await authApi.reset(token, password);
      setDone(true);
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <AuthShell title="Choose a new password" footer={<Link className="underline" to="/login">Back to sign in</Link>}>
      {!token ? (
        <ErrorBanner message="This reset link is incomplete. Request a new one." />
      ) : done ? (
        <p role="status" className="rounded-md bg-mint/40 p-4 text-sm">Password updated. You can now <Link className="underline" to="/login">sign in</Link>.</p>
      ) : (
        <form onSubmit={submit} className="space-y-4" noValidate>
          <ErrorBanner message={error} />
          <Field label="New password" type="password" autoComplete="new-password" required value={password}
            onChange={(e) => setPassword(e.target.value)} hint="At least 10 characters, mixed case, with a number." />
          <button className="btn-primary w-full" disabled={busy || password.length < 10}>{busy ? <Spinner label="Saving" /> : "Update password"}</button>
        </form>
      )}
    </AuthShell>
  );
}
