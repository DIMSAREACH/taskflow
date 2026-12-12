import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { QueryClientProvider } from "@tanstack/react-query";
import { afterEach, describe, expect, it, vi } from "vitest";
import { createAppQueryClient } from "@/app/queryClient";
import { AppRoutes } from "@/app/router";
import { AuthProvider } from "@/features/auth/AuthContext";
import { fetchCurrentUser } from "@/features/auth/api";

function renderWithAuth(initialPath = "/login") {
  const queryClient = createAppQueryClient();
  return render(
    <QueryClientProvider client={queryClient}>
      <AuthProvider restoreOnMount={false}>
        <MemoryRouter initialEntries={[initialPath]}>
          <AppRoutes />
        </MemoryRouter>
      </AuthProvider>
    </QueryClientProvider>,
  );
}

describe("Login Flow & Session Behavior (TF-031)", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("validates login inputs client-side without calling the API", async () => {
    const fetchSpy = vi.spyOn(globalThis, "fetch");
    const user = userEvent.setup();

    renderWithAuth("/login");

    await user.click(screen.getByRole("button", { name: "Sign in" }));

    expect(await screen.findByText("Enter a valid email address.")).toBeInTheDocument();
    expect(screen.getByText("Enter your password.")).toBeInTheDocument();
    expect(fetchSpy).not.toHaveBeenCalled();
  });

  it("toggles password visibility and displays recovery guidance when clicking Forgot password", async () => {
    const user = userEvent.setup();
    renderWithAuth("/login");

    const passwordInput = screen.getByLabelText(/^Password/i);
    expect(passwordInput).toHaveAttribute("type", "password");

    await user.click(screen.getByRole("button", { name: "Show password" }));
    expect(passwordInput).toHaveAttribute("type", "text");

    await user.click(screen.getByRole("button", { name: "Forgot password?" }));
    expect(screen.getByRole("status")).toHaveTextContent(/password reset is coming/i);
  });

  it("authenticates user, redirects to dashboard, shows signed-in state, and attaches Bearer token", async () => {
    const fetchSpy = vi
      .spyOn(globalThis, "fetch")
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify({
            access_token: "test-jwt-access-token",
            token_type: "bearer",
            expires_in: 900,
            session_id: "00000000-0000-0000-0000-000000000099",
            user: {
              id: "00000000-0000-0000-0000-000000000001",
              email: "alex@company.com",
              full_name: "Alex Rivera",
              system_role: "regular_user",
              email_verified: true,
              timezone: "UTC",
              avatar_url: null,
            },
          }),
          { status: 200, headers: { "Content-Type": "application/json" } },
        ),
      )
      .mockResolvedValueOnce(
        new Response(JSON.stringify({ status: "ok", service: "TaskFlow API", version: "0.1.0" }), {
          status: 200,
          headers: { "Content-Type": "application/json" },
        }),
      )
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify({
            id: "00000000-0000-0000-0000-000000000001",
            email: "alex@company.com",
            full_name: "Alex Rivera",
            system_role: "regular_user",
            email_verified: true,
            timezone: "UTC",
            avatar_url: null,
          }),
          { status: 200, headers: { "Content-Type": "application/json" } },
        ),
      );
    const user = userEvent.setup();

    renderWithAuth("/login");

    await user.type(screen.getByLabelText(/Work email/i), "Alex@Company.com");
    await user.type(screen.getByLabelText(/^Password/i), "SecurePassword2026!");
    await user.click(screen.getByRole("button", { name: "Sign in" }));

    expect(
      await screen.findByRole("heading", { name: "Welcome back, Alex Rivera" }),
    ).toBeInTheDocument();
    expect(screen.getByLabelText("Signed in as Alex Rivera")).toBeInTheDocument();

    // Subsequent authenticated API call includes in-memory Bearer token
    await fetchCurrentUser();

    await waitFor(() => {
      expect(fetchSpy).toHaveBeenCalledTimes(3);
    });
    const meCallInit = fetchSpy.mock.calls[2]?.[1];
    const meHeaders = new Headers(meCallInit?.headers);
    expect(meHeaders.get("Authorization")).toBe("Bearer test-jwt-access-token");
  });

  it("displays generic alert for invalid credentials while preserving entered email", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(
        JSON.stringify({
          error: {
            code: "INVALID_CREDENTIALS",
            message: "Invalid email or password.",
            request_id: "req-login-401",
          },
        }),
        { status: 401, headers: { "Content-Type": "application/json" } },
      ),
    );
    const user = userEvent.setup();

    renderWithAuth("/login");

    await user.type(screen.getByLabelText(/Work email/i), "alex@company.com");
    await user.type(screen.getByLabelText(/^Password/i), "WrongPassword2026!");
    await user.click(screen.getByRole("button", { name: "Sign in" }));

    expect(await screen.findByRole("alert")).toHaveTextContent("Invalid email or password.");
    expect(screen.getByLabelText(/Work email/i)).toHaveValue("alex@company.com");
  });

  it("displays email verification reminder with verify-email link on 403 EMAIL_NOT_VERIFIED", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(
        JSON.stringify({
          error: {
            code: "EMAIL_NOT_VERIFIED",
            message: "Please verify your email address before signing in.",
            request_id: "req-login-403",
          },
        }),
        { status: 403, headers: { "Content-Type": "application/json" } },
      ),
    );
    const user = userEvent.setup();

    renderWithAuth("/login");

    await user.type(screen.getByLabelText(/Work email/i), "pending@company.com");
    await user.type(screen.getByLabelText(/^Password/i), "SecurePassword2026!");
    await user.click(screen.getByRole("button", { name: "Sign in" }));

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Please verify your email address before signing in.",
    );
    const verifyLink = screen.getByRole("link", { name: /Verify your email or resend link/i });
    expect(verifyLink).toHaveAttribute("href", "/verify-email");
  });

  it("displays rate-limit feedback on 429 RATE_LIMITED", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(
        JSON.stringify({
          error: {
            code: "RATE_LIMITED",
            message: "Too many requests. Please try again later.",
            request_id: "req-login-429",
          },
        }),
        { status: 429, headers: { "Content-Type": "application/json" } },
      ),
    );
    const user = userEvent.setup();

    renderWithAuth("/login");

    await user.type(screen.getByLabelText(/Work email/i), "alex@company.com");
    await user.type(screen.getByLabelText(/^Password/i), "WrongPassword2026!");
    await user.click(screen.getByRole("button", { name: "Sign in" }));

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Too many requests. Please try again later.",
    );
  });
});
