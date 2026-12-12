import { apiRequest } from "@/lib/api";

export interface RegisterPayload {
  full_name: string;
  email: string;
  password: string;
}

export interface RegisterResult {
  user_id: string;
  email_masked: string;
  full_name: string;
  email_verified: boolean;
  message: string;
}

export interface VerifyEmailResult {
  verified: boolean;
  message: string;
}

export interface ResendVerificationResult {
  message: string;
  cooldown_seconds: number;
}

export interface AuthUser {
  id: string;
  email: string;
  full_name: string;
  system_role: string;
  email_verified: boolean;
  timezone: string;
  avatar_url: string | null;
}

export interface LoginPayload {
  email: string;
  password: string;
}

export interface LoginResult {
  access_token: string;
  token_type: "bearer";
  expires_in: number;
  session_id: string;
  user: AuthUser;
}

export interface LogoutResult {
  message: string;
}

export interface LogoutAllResult {
  message: string;
  revoked_count: number;
}

export interface SessionInfo {
  id: string;
  user_agent: string | null;
  ip_address: string | null;
  created_at: string;
  expires_at: string;
  is_current: boolean;
}

export async function registerAccount(payload: RegisterPayload): Promise<RegisterResult> {
  return apiRequest<RegisterResult>("/auth/register", {
    method: "POST",
    body: payload,
    skipAuthRefresh: true,
  });
}

export async function verifyEmailToken(token: string): Promise<VerifyEmailResult> {
  return apiRequest<VerifyEmailResult>("/auth/verify-email", {
    method: "POST",
    body: { token },
    skipAuthRefresh: true,
  });
}

export async function resendVerificationEmail(email: string): Promise<ResendVerificationResult> {
  return apiRequest<ResendVerificationResult>("/auth/resend-verification", {
    method: "POST",
    body: { email },
    skipAuthRefresh: true,
  });
}

export async function loginAccount(payload: LoginPayload): Promise<LoginResult> {
  return apiRequest<LoginResult>("/auth/login", {
    method: "POST",
    body: payload,
    skipAuthRefresh: true,
  });
}

export async function refreshSession(): Promise<LoginResult> {
  return apiRequest<LoginResult>("/auth/refresh", {
    method: "POST",
    skipAuthRefresh: true,
  });
}

export async function logoutAccount(): Promise<LogoutResult> {
  return apiRequest<LogoutResult>("/auth/logout", {
    method: "POST",
    skipAuthRefresh: true,
  });
}

export async function logoutAllSessions(): Promise<LogoutAllResult> {
  return apiRequest<LogoutAllResult>("/auth/logout-all", {
    method: "POST",
  });
}

export async function listActiveSessions(): Promise<SessionInfo[]> {
  return apiRequest<SessionInfo[]>("/auth/sessions");
}

export async function fetchCurrentUser(): Promise<AuthUser> {
  return apiRequest<AuthUser>("/auth/me");
}
