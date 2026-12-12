import { createContext } from "react";
import type { AuthUser, LoginResult } from "@/features/auth/api";

export interface AuthContextValue {
  user: AuthUser | null;
  accessToken: string | null;
  sessionId: string | null;
  isAuthenticated: boolean;
  isRestoring: boolean;
  setSession: (result: LoginResult) => void;
  clearSession: () => void;
  refresh: () => Promise<string | null>;
  logout: () => Promise<void>;
}

const noop = () => undefined;
const asyncNull = async () => null;
const asyncVoid = async () => undefined;

export const AuthContext = createContext<AuthContextValue>({
  user: null,
  accessToken: null,
  sessionId: null,
  isAuthenticated: false,
  isRestoring: false,
  setSession: noop,
  clearSession: noop,
  refresh: asyncNull,
  logout: asyncVoid,
});
