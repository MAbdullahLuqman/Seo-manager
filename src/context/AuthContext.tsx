"use client";

import { useEffect, useMemo, useState, type ReactNode } from "react";
import { API_BASE } from "@/lib/api-client";
import { AuthContext, type AuthContextValue, type SessionUser } from "@/context/auth";

interface AuthProviderProps {
  children: ReactNode;
}

export function AuthProvider({ children }: AuthProviderProps) {
  const [user, setUser] = useState<SessionUser | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetch(`${API_BASE}/api/auth/me`, { credentials: "include" })
      .then((response) => (response.ok ? response.json() : null))
      .then((nextUser: SessionUser | null) => setUser(nextUser))
      .finally(() => setLoading(false));
  }, []);

  const value = useMemo<AuthContextValue>(
    () => ({
      user,
      loading,
      isAuthenticated: Boolean(user),
      signInWithGoogle: async () => {
        window.location.href = `${API_BASE}/api/auth/google/login`;
      },
      signOut: async () => {
        window.location.href = `${API_BASE}/api/auth/logout`;
      },
    }),
    [loading, user],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
