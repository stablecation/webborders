import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import { api } from "@/lib/api";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  // null = still checking, false = anonymous, object = signed in
  const [user, setUser] = useState(null);

  const check = useCallback(async () => {
    try {
      const { data } = await api.get("/auth/me");
      setUser(data);
    } catch {
      try {
        const { data } = await api.post("/auth/refresh");
        setUser(data);
      } catch {
        setUser(false);
      }
    }
  }, []);

  useEffect(() => {
    check();
  }, [check]);

  const value = useMemo(() => ({
    user,
    login: async (email, password) => {
      const { data } = await api.post("/auth/login", { email, password });
      setUser(data);
      return data;
    },
    register: async (email, password) => {
      // Registration answers the same for new and existing addresses, so signing in is a separate step.
      await api.post("/auth/register", { email, password });
      try {
        const { data } = await api.post("/auth/login", { email, password });
        setUser(data);
        return data;
      } catch (error) {
        if (error?.response?.status === 401) return null;
        throw error;
      }
    },
    logout: async () => {
      await api.post("/auth/logout");
      setUser(false);
    },
  }), [user]);

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export const useAuth = () => useContext(AuthContext);
