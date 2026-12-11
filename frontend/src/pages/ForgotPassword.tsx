import { FormEvent, useState } from "react";
import { Link } from "react-router-dom";
import AuthShell from "../components/AuthShell";
import Field from "../components/Field";
import { ErrorBanner, Spinner } from "../components/ui";
import { authApi } from "../services/api";
import { errorMessage } from "../utils/format";

export default function ForgotPassword() {
  const [email, setEmail] = useState("");
  const [sent, setSent] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function submit(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await authApi.forgot(email);
      setSent(true);
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <AuthShell title="Reset your password" subtitle="We'll email you a link if an account exists for that address."
      footer={<Link className="underline" to="/login">Back to sign in</Link>}>
      {sent ? (
        <p role="status" className="rounded-md bg-mint/40 p-4 text-sm">
          If an account exists for <strong>{email}</strong>, a reset link is on its way. It expires in 30 minutes.
        </p>
      ) : (
        <form onSubmit={submit} className="space-y-4" noValidate>
          <ErrorBanner message={error} />
          <Field label="Email" type="email" autoComplete="email" required value={email} onChange={(e) => setEmail(e.target.value)} />
          <button className="btn-primary w-full" disabled={busy || !email}>{busy ? <Spinner label="Sending" /> : "Send reset link"}</button>
        </form>
      )}
    </AuthShell>
  );
}
