import { useId, type InputHTMLAttributes } from "react";

interface Props extends InputHTMLAttributes<HTMLInputElement> {
  label: string;
  hint?: string;
  error?: string | null;
}

/** Accessible labelled input: label, hint and error are programmatically linked. */
export default function Field({ label, hint, error, className = "", ...rest }: Props) {
  const id = useId();
  const hintId = `${id}-hint`;
  const errId = `${id}-err`;
  return (
    <div>
      <label htmlFor={id} className="label">{label}</label>
      <input
        id={id}
        className={`input ${className}`}
        aria-invalid={!!error}
        aria-describedby={[hint ? hintId : "", error ? errId : ""].filter(Boolean).join(" ") || undefined}
        {...rest}
      />
      {hint && <p id={hintId} className="mt-1 text-xs text-muted">{hint}</p>}
      {error && <p id={errId} role="alert" className="mt-1 text-xs font-medium">{error}</p>}
    </div>
  );
}
