import { useCallback, useState } from "react";
import { errorMessage } from "../utils/format";

/** Runs an async action and tracks loading / error / result state for the UI. */
export function useRun<T>() {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<T | null>(null);

  const run = useCallback(async (fn: () => Promise<T>) => {
    setLoading(true);
    setError(null);
    setResult(null);
    try {
      setResult(await fn());
    } catch (e) {
      setError(errorMessage(e));
    } finally {
      setLoading(false);
    }
  }, []);

  return { loading, error, result, run };
}
