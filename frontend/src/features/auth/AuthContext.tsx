import { useCallback, useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { setAccessTokenGetter, setSessionRefreshHandler } from "@/lib/api";
import {
  logoutAccount,
  refreshSession,
  type AuthUser,
  type LoginResult,
} from "@/features/auth/api";
import { AuthContext, type AuthContextValue } from "@/features/auth/authContextValue";

export interface AuthProviderProps {
  children: ReactNode;
  restoreOnMount?: boolean;
}

export function AuthProvider({ children, restoreOnMount = true }: AuthProviderProps) {
  const [user, setUser] = useState<AuthUser | null>(null);
  const [accessToken, setAccessToken] = useState<string | null>(null);
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [isRestoring, setIsRestoring] = useState<boolean>(restoreOnMount);

  const tokenRef = useRef<string | null>(null);
  const versionRef = useRef<number>(0);
  const inFlightRefreshRef = useRef<Promise<string | null> | null>(null);

  const applySession = useCallback((result: LoginResult) => {
    versionRef.current += 1;
    tokenRef.current = result.access_token;
    setAccessToken(result.access_token);
    setSessionId(result.session_id);
    setUser(result.user);
  }, []);

  const clearSession = useCallback(() => {
    versionRef.current += 1;
    tokenRef.current = null;
    setAccessToken(null);
    setSessionId(null);
    setUser(null);
  }, []);

  const refresh = useCallback(async (): Promise<string | null> => {
    if (inFlightRefreshRef.current) {
      return inFlightRefreshRef.current;
    }

    const startVersion = versionRef.current;
    const promise = refreshSession()
      .then((result) => {
        if (versionRef.current === startVersion) {
          applySession(result);
        }
        return result.access_token;
      })
      .catch(() => {
        if (versionRef.current === startVersion) {
          clearSession();
        }
        return null;
      })
      .finally(() => {
        inFlightRefreshRef.current = null;
      });

    inFlightRefreshRef.current = promise;
    return promise;
  }, [applySession, clearSession]);

  const logout = useCallback(async (): Promise<void> => {
    try {
      await logoutAccount();
    } catch {
      // Clear local session state even if network or server session is already gone.
    } finally {
      clearSession();
    }
  }, [clearSession]);

  useEffect(() => {
    setAccessTokenGetter(() => tokenRef.current);
    setSessionRefreshHandler(refresh);
    return () => {
      setAccessTokenGetter(null);
      setSessionRefreshHandler(null);
    };
  }, [refresh]);

  useEffect(() => {
    if (!restoreOnMount) {
      setIsRestoring(false);
      return;
    }

    let cancelled = false;
    setIsRestoring(true);
    refresh().finally(() => {
      if (!cancelled) {
        setIsRestoring(false);
      }
    });

    return () => {
      cancelled = true;
    };
  }, [restoreOnMount, refresh]);

  const value = useMemo<AuthContextValue>(
    () => ({
      user,
      accessToken,
      sessionId,
      isAuthenticated: Boolean(user && accessToken),
      isRestoring,
      setSession: applySession,
      clearSession,
      refresh,
      logout,
    }),
    [user, accessToken, sessionId, isRestoring, applySession, clearSession, refresh, logout],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
