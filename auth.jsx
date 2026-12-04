import { createContext, useCallback, useContext, useEffect, useState } from "react";
import { api, tokenStore } from "./api.js";

const Ctx = createContext(null);
export const useAuth = () => useContext(Ctx);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [ready, setReady] = useState(false);

  const refresh = useCallback(async () => {
    if (!tokenStore.get()) {
      setUser(null);
      setReady(true);
      return;
    }
    try {
      setUser(await api("/auth/me"));
    } catch {
      setUser(null);
    }
    setReady(true);
  }, []);

  useEffect(() => {
    refresh();
    const onLogout = () => setUser(null);
    window.addEventListener("gl-logout", onLogout);
    return () => window.removeEventListener("gl-logout", onLogout);
  }, [refresh]);

  const finish = async (tok) => {
    tokenStore.set(tok.access_token);
    await refresh();
  };
  const logout = async () => {
    try {
      await api("/auth/logout", { method: "POST" });
    } catch {
      /* session déjà invalide */
    }
    tokenStore.clear();
    setUser(null);
  };

  return <Ctx.Provider value={{ user, ready, refresh, finish, logout }}>{children}</Ctx.Provider>;
}
