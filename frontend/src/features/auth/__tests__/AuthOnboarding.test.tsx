import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { QueryClientProvider } from "@tanstack/react-query";
import { afterEach, describe, expect, it, vi } from "vitest";
import { createAppQueryClient } from "@/app/queryClient";
import { AppRoutes } from "@/app/router";

function renderRoute(initialPath: string) {
  const queryClient = createAppQueryClient();
  return render(
    <QueryClientProvider client={queryClient}>
      <MemoryRouter initialEntries={[initialPath]}>
        <AppRoutes />
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

describe("Registration & Onboarding Flow (TF-030)", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("validates registration inputs client-side without calling the API", async () => {
    const fetchSpy = vi.spyOn(globalThis, "fetch");
    const user = userEvent.setup();

    renderRoute("/register");

    await user.click(screen.getByRole("button", { name: "Create account" }));

    expect(await screen.findByText("Full name must be at least 2 characters.")).toBeInTheDocument();
    expect(screen.getByText("Enter a valid email address.")).toBeInTheDocument();
    expect(screen.getByText("Password must be at least 12 characters.")).toBeInTheDocument();
    expect(screen.getByText("Confirm your password.")).toBeInTheDocument();
    expect(fetchSpy).not.toHaveBeenCalled();

    // Verify password mismatch validation
    await user.type(screen.getByLabelText(/Full name/i), "Alex Rivera");
    await user.type(screen.getByLabelText(/Work email/i), "alex@company.com");
    await user.type(screen.getByLabelText(/^Password/i), "SecurePassword2026!");
    await user.type(screen.getByLabelText(/^Confirm password/i), "DifferentPassword2026!");
    await user.click(screen.getByRole("button", { name: "Create account" }));

    expect(await screen.findByText("Passwords do not match.")).toBeInTheDocument();
    expect(fetchSpy).not.toHaveBeenCalled();
  });

  it("toggles password visibility via accessible show/hide controls", async () => {
    const user = userEvent.setup();
    renderRoute("/register");

    const passwordInput = screen.getByLabelText(/^Password/i);
    expect(passwordInput).toHaveAttribute("type", "password");

    const toggleButton = screen.getByRole("button", { name: "Show password" });
    await user.click(toggleButton);

    expect(passwordInput).toHaveAttribute("type", "text");
    expect(screen.getByRole("button", { name: "Hide password" })).toHaveAttribute(
      "aria-pressed",
      "true",
    );
  });

  it("submits valid registration and navigates to check-email state with 60s cooldown", async () => {
    const fetchSpy = vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(
        JSON.stringify({
          user_id: "00000000-0000-0000-0000-000000000001",
          email_masked: "al***a@company.com",
          full_name: "Alex Rivera",
          email_verified: false,
          message: "Account created. Please check your email to verify your address.",
        }),
        { status: 201, headers: { "Content-Type": "application/json" } },
      ),
    );
    const user = userEvent.setup();

    renderRoute("/register");

    await user.type(screen.getByLabelText(/Full name/i), "Alex Rivera");
    await user.type(screen.getByLabelText(/Work email/i), "alex.rivera@company.com");
    await user.type(screen.getByLabelText(/^Password/i), "SecurePassword2026!");
    await user.type(screen.getByLabelText(/^Confirm password/i), "SecurePassword2026!");
    await user.click(screen.getByRole("button", { name: "Create account" }));

    expect(
      await screen.findByRole("heading", { level: 1, name: "Check your email" }),
    ).toBeInTheDocument();
    expect(screen.getByText(/al\*\*\*a@company\.com/)).toBeInTheDocument();

    const resendButton = screen.getByRole("button", {
      name: /Resend verification email \(60s\)/i,
    });
    expect(resendButton).toBeDisabled();
    expect(fetchSpy).toHaveBeenCalledTimes(1);
  });

  it("displays actionable server error banner on duplicate email while preserving inputs", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(
        JSON.stringify({
          error: {
            code: "EMAIL_ALREADY_REGISTERED",
            message: "An account with this email address already exists.",
            request_id: "req-123",
          },
        }),
        { status: 409, headers: { "Content-Type": "application/json" } },
      ),
    );
    const user = userEvent.setup();

    renderRoute("/register");

    await user.type(screen.getByLabelText(/Full name/i), "Alex Rivera");
    await user.type(screen.getByLabelText(/Work email/i), "alex@company.com");
    await user.type(screen.getByLabelText(/^Password/i), "SecurePassword2026!");
    await user.type(screen.getByLabelText(/^Confirm password/i), "SecurePassword2026!");
    await user.click(screen.getByRole("button", { name: "Create account" }));

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "An account with this email address already exists.",
    );
    expect(screen.getByLabelText(/Full name/i)).toHaveValue("Alex Rivera");
    expect(screen.getByLabelText(/Work email/i)).toHaveValue("alex@company.com");
  });

  it("auto-verifies a valid email token and displays the verified confirmation state", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(
        JSON.stringify({
          verified: true,
          message: "Your email address has been verified. You can now sign in.",
        }),
        { status: 200, headers: { "Content-Type": "application/json" } },
      ),
    );

    renderRoute("/verify-email?token=valid-verification-token-123456");

    expect(
      await screen.findByRole("heading", { level: 1, name: "Email verified" }),
    ).toBeInTheDocument();
    expect(
      screen.getByText("Your email address has been verified. You can now sign in."),
    ).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /Sign in to TaskFlow/i })).toBeInTheDocument();
  });

  it("handles an expired token and allows requesting a fresh verification link", async () => {
    const fetchSpy = vi
      .spyOn(globalThis, "fetch")
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify({
            error: {
              code: "INVALID_OR_EXPIRED_TOKEN",
              message: "Verification link is invalid or has expired.",
              request_id: "req-456",
            },
          }),
          { status: 400, headers: { "Content-Type": "application/json" } },
        ),
      )
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify({
            message:
              "If an unverified account exists for that email, a verification link has been sent.",
            cooldown_seconds: 60,
          }),
          { status: 200, headers: { "Content-Type": "application/json" } },
        ),
      );
    const user = userEvent.setup();

    renderRoute("/verify-email?token=expired-verification-token-123456");

    expect(
      await screen.findByRole("heading", { level: 1, name: "Verification link expired" }),
    ).toBeInTheDocument();
    expect(screen.getByRole("alert")).toHaveTextContent(
      "Verification link is invalid or has expired.",
    );

    await user.type(screen.getByLabelText(/Account email/i), "alex@company.com");
    await user.click(screen.getByRole("button", { name: "Resend verification email" }));

    await waitFor(() => {
      expect(screen.getByRole("status")).toHaveTextContent(
        "If an unverified account exists for that email, a verification link has been sent.",
      );
    });
    expect(fetchSpy).toHaveBeenCalledTimes(2);
  });
});
