import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { QueryClientProvider } from "@tanstack/react-query";
import { afterEach, describe, expect, it, vi } from "vitest";
import { createAppQueryClient } from "@/app/queryClient";
import { AppRoutes } from "@/app/router";
import { AuthProvider } from "@/features/auth/AuthContext";
import { fetchCurrentUser, type AuthUser, type LoginResult } from "@/features/auth/api";

const MOCK_USER: AuthUser = {
  id: "00000000-0000-0000-0000-000000000001",
  email: "alex@company.com",
  full_name: "Alex Rivera",
  system_role: "regular_user",
  email_verified: true,
  timezone: "UTC",
  avatar_url: null,
};

function makeLoginResult(token: string, sessionId: string): LoginResult {
  return {
    access_token: token,
    token_type: "bearer",
    expires_in: 900,
    session_id: sessionId,
    user: MOCK_USER,
  };
}

function renderLifecycleApp(initialPath = "/", restoreOnMount = true) {
  const queryClient = createAppQueryClient();
  return render(
    <QueryClientProvider client={queryClient}>
      <AuthProvider restoreOnMount={restoreOnMount}>
        <MemoryRouter initialEntries={[initialPath]}>
          <AppRoutes />
        </MemoryRouter>
      </AuthProvider>
    </QueryClientProvider>,
  );
}

describe("Logout & Session Lifecycle (TF-032)", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("silently restores an active session on mount and signs out cleanly to /login", async () => {
    const fetchSpy = vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
      const url = typeof input === "string" ? input : input.toString();
      if (url.endsWith("/auth/refresh")) {
        return new Response(
          JSON.stringify(makeLoginResult("restored-access-token", "session-restored")),
          { status: 200, headers: { "Content-Type": "application/json" } },
        );
      }
      if (url.endsWith("/auth/logout")) {
        return new Response(JSON.stringify({ message: "Signed out successfully." }), {
          status: 200,
          headers: { "Content-Type": "application/json" },
        });
      }
      return new Response(
        JSON.stringify({ status: "ok", service: "TaskFlow API", version: "0.1.0" }),
        {
          status: 200,
          headers: { "Content-Type": "application/json" },
        },
      );
    });

    const user = userEvent.setup();
    renderLifecycleApp("/", true);

    expect(
      await screen.findByRole("heading", { name: "Welcome back, Alex Rivera" }),
    ).toBeInTheDocument();
    expect(screen.getByLabelText("Signed in as Alex Rivera")).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: "Sign out" }));

    expect(
      await screen.findByRole("heading", { level: 1, name: "Sign in to TaskFlow" }),
    ).toBeInTheDocument();

    const calledUrls = fetchSpy.mock.calls.map((call) => String(call[0]));
    expect(calledUrls.some((url) => url.endsWith("/auth/refresh"))).toBe(true);
    expect(calledUrls.some((url) => url.endsWith("/auth/logout"))).toBe(true);
  });

  it("deduplicates concurrent 401 refresh calls and retries protected requests with the rotated token", async () => {
    let refreshCount = 0;

    vi.spyOn(globalThis, "fetch").mockImplementation(async (input, init) => {
      const url = typeof input === "string" ? input : input.toString();
      if (url.endsWith("/auth/refresh")) {
        refreshCount += 1;
        return new Response(
          JSON.stringify(makeLoginResult("rotated-access-token", "session-rotated")),
          { status: 200, headers: { "Content-Type": "application/json" } },
        );
      }
      if (url.endsWith("/auth/me")) {
        const headers = new Headers(init?.headers);
        if (headers.get("Authorization") === "Bearer rotated-access-token") {
          return new Response(JSON.stringify(MOCK_USER), {
            status: 200,
            headers: { "Content-Type": "application/json" },
          });
        }
        return new Response(
          JSON.stringify({
            error: { code: "INVALID_ACCESS_TOKEN", message: "Invalid or expired access token." },
          }),
          { status: 401, headers: { "Content-Type": "application/json" } },
        );
      }
      return new Response(
        JSON.stringify({ status: "ok", service: "TaskFlow API", version: "0.1.0" }),
        {
          status: 200,
          headers: { "Content-Type": "application/json" },
        },
      );
    });

    renderLifecycleApp("/", false);

    // Fire two concurrent /auth/me calls that both initially hit 401
    const [first, second] = await Promise.all([fetchCurrentUser(), fetchCurrentUser()]);

    expect(first.email).toBe("alex@company.com");
    expect(second.email).toBe("alex@company.com");
    expect(refreshCount).toBe(1);

    await waitFor(() => {
      expect(screen.getByLabelText("Signed in as Alex Rivera")).toBeInTheDocument();
    });
  });

  it("clears session cleanly when silent restore fails with 401", async () => {
    vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
      const url = typeof input === "string" ? input : input.toString();
      if (url.endsWith("/auth/refresh")) {
        return new Response(
          JSON.stringify({
            error: { code: "REFRESH_TOKEN_MISSING", message: "Refresh token is missing." },
          }),
          { status: 401, headers: { "Content-Type": "application/json" } },
        );
      }
      return new Response(
        JSON.stringify({ status: "ok", service: "TaskFlow API", version: "0.1.0" }),
        {
          status: 200,
          headers: { "Content-Type": "application/json" },
        },
      );
    });

    renderLifecycleApp("/", true);

    expect(await screen.findByRole("heading", { name: "Welcome to TaskFlow" })).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Sign out" })).not.toBeInTheDocument();
  });
});
