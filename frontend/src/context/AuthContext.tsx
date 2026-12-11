import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import { authApi, refreshTokens, tokens } from "../services/api";
import type { User } from "../types";

interface AuthCtx {
  user: User | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (email: string, password: string, fullName: string) => Promise<void>;
  logout: () => Promise<void>;
}

const Ctx = createContext<AuthCtx | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);

  // Restore the session on page load using the stored refresh token.
  useEffect(() => {
    let cancelled = false;
    (async () => {
      if (tokens.hasRefresh()) {
        try {
          await refreshTokens();
          const me = await authApi.me();
          if (!cancelled) setUser(me);
        } catch {
          tokens.clear();
        }
      }
      if (!cancelled) setLoading(false);
    })();
    return () => { cancelled = true; };
  }, []);

  // The API layer fires this when a refresh fails mid-session.
  useEffect(() => {
    const on = () => setUser(null);
    window.addEventListener("tg:logout", on);
    return () => window.removeEventListener("tg:logout", on);
  }, []);

  const login = useCallback(async (email: string, password: string) => {
    await authApi.login(email, password);
    setUser(await authApi.me());
  }, []);

  const register = useCallback(async (email: string, password: string, fullName: string) => {
    await authApi.register(email, password, fullName);
    await login(email, password);
  }, [login]);

  const logout = useCallback(async () => {
    await authApi.logout();
    setUser(null);
  }, []);

  const value = useMemo(() => ({ user, loading, login, register, logout }), [user, loading, login, register, logout]);
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export function useAuth(): AuthCtx {
  const c = useContext(Ctx);
  if (!c) throw new Error("useAuth must be used inside AuthProvider");
  return c;
}
