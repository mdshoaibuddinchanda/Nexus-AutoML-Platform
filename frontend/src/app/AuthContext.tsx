import { useEffect, useMemo, useState } from 'react';
import { api } from '../api';
import type { User } from '../types';
import { AuthContext, type AuthContextValue } from './auth-context';

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);
  const [sessionWarning, setSessionWarning] = useState(false);
  const [sessionCycle, setSessionCycle] = useState(0);

  useEffect(() => {
    api.me()
      .then(setUser)
      .catch(() => setUser(null))
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    if (!user) {
      setSessionWarning(false);
      return;
    }
    const warningTimer = window.setTimeout(() => setSessionWarning(true), 25 * 60 * 1000);
    const expiryTimer = window.setTimeout(() => {
      setUser(null);
      setSessionWarning(false);
      window.dispatchEvent(new CustomEvent('nexus:session-expired'));
    }, 30 * 60 * 1000);
    return () => {
      window.clearTimeout(warningTimer);
      window.clearTimeout(expiryTimer);
    };
  }, [sessionCycle, user]);

  useEffect(() => {
    function handleSessionExpired() {
      setUser((current) => {
        if (current) setSessionWarning(false);
        return current ? null : current;
      });
    }
    window.addEventListener('nexus:session-expired', handleSessionExpired);
    return () => window.removeEventListener('nexus:session-expired', handleSessionExpired);
  }, []);

  const value = useMemo<AuthContextValue>(
    () => ({
      user,
      loading,
      async signIn(username, password) {
        await api.login(username, password);
        setUser(await api.me());
      },
      async signUp(username, password) {
        await api.register(username, password);
        await api.login(username, password);
        setUser(await api.me());
      },
      signOut() {
        void api.logout();
        setSessionWarning(false);
        setUser(null);
      },
      sessionWarning,
      async extendSession() {
        await api.refreshSession();
        setSessionWarning(false);
        setSessionCycle((cycle) => cycle + 1);
      },
    }),
    [loading, sessionWarning, user],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
