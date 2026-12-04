import { createContext, ReactNode, useCallback, useContext, useEffect, useState } from "react";
import * as api from "../services/api";

interface AuthState {
  user: api.User | null; ready: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (email: string, password: string) => Promise<void>;
  logout: () => void;
}
const Ctx = createContext<AuthState | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<api.User | null>(null);
  const [ready, setReady] = useState(!api.getToken());

  useEffect(() => {
    if (api.getToken()) api.me().then(setUser).catch(() => api.setToken(null)).finally(() => setReady(true));
  }, []);
  useEffect(() => {
    const out = () => setUser(null);
    window.addEventListener("dv-unauthorized", out);
    return () => window.removeEventListener("dv-unauthorized", out);
  }, []);

  const finish = useCallback((r: { token: string; user: api.User }) => { api.setToken(r.token); setUser(r.user); }, []);
  const value: AuthState = {
    user, ready,
    login: async (e, p) => finish(await api.login(e, p)),
    register: async (e, p) => finish(await api.register(e, p)),
    logout: () => { api.setToken(null); setUser(null); },
  };
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export function useAuth(): AuthState {
  const v = useContext(Ctx);
  if (!v) throw new Error("useAuth must be used inside AuthProvider");
  return v;
}
