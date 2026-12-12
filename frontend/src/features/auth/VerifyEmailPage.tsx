import { useEffect, useState } from "react";
import { Link, useLocation, useSearchParams } from "react-router-dom";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { CheckCircle2, MailCheck } from "lucide-react";
import { AuthLayout, Button, ErrorState, Input, LoadingSkeleton } from "@/components";
import { ApiError } from "@/lib/api";
import { resendVerificationEmail, verifyEmailToken } from "@/features/auth/api";
import {
  resendVerificationSchema,
  type ResendVerificationFormValues,
} from "@/features/auth/schemas";

interface VerifyLocationState {
  email?: string;
  emailMasked?: string;
  justRegistered?: boolean;
}

type TokenVerificationState =
  | { status: "idle" }
  | { status: "verifying" }
  | { status: "verified"; message: string }
  | { status: "error"; message: string };

export function VerifyEmailPage() {
  const [searchParams] = useSearchParams();
  const location = useLocation();
  const state = (location.state as VerifyLocationState | null) ?? null;
  const token = searchParams.get("token");

  const [tokenState, setTokenState] = useState<TokenVerificationState>(() =>
    token ? { status: "verifying" } : { status: "idle" },
  );
  const [cooldown, setCooldown] = useState<number>(state?.justRegistered ? 60 : 0);
  const [resendFeedback, setResendFeedback] = useState<string | null>(null);
  const [resendError, setResendError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<ResendVerificationFormValues>({
    resolver: zodResolver(resendVerificationSchema),
    defaultValues: {
      email: state?.email ?? "",
    },
  });

  useEffect(() => {
    if (!token) {
      return;
    }

    let cancelled = false;
    setTokenState({ status: "verifying" });

    verifyEmailToken(token)
      .then((res) => {
        if (!cancelled) {
          setTokenState({ status: "verified", message: res.message });
        }
      })
      .catch((err: unknown) => {
        if (!cancelled) {
          const message =
            err instanceof ApiError ? err.message : "Verification link is invalid or has expired.";
          setTokenState({ status: "error", message });
        }
      });

    return () => {
      cancelled = true;
    };
  }, [token]);

  useEffect(() => {
    if (cooldown <= 0) {
      return;
    }
    const timer = window.setInterval(() => {
      setCooldown((prev) => (prev <= 1 ? 0 : prev - 1));
    }, 1000);
    return () => window.clearInterval(timer);
  }, [cooldown]);

  const handleResend = async (values: ResendVerificationFormValues) => {
    setResendFeedback(null);
    setResendError(null);
    try {
      const result = await resendVerificationEmail(values.email);
      setResendFeedback(result.message);
      setCooldown(result.cooldown_seconds);
    } catch (error) {
      if (error instanceof ApiError) {
        setResendError(error.message);
      } else {
        setResendError("Unable to resend verification email right now. Please try again.");
      }
    }
  };

  if (tokenState.status === "verifying") {
    return (
      <AuthLayout title="Verifying your email" subtitle="Confirming your verification link...">
        <LoadingSkeleton lines={3} label="Verifying email token" />
      </AuthLayout>
    );
  }

  if (tokenState.status === "verified") {
    return (
      <AuthLayout title="Email verified" subtitle="Your TaskFlow account is ready.">
        <div className="flex flex-col items-center text-center">
          <div className="mb-3 flex h-12 w-12 items-center justify-center rounded-full bg-emerald-100 text-semantic-success">
            <CheckCircle2 className="h-6 w-6" aria-hidden="true" />
          </div>
          <p className="text-sm text-ink-secondary">{tokenState.message}</p>
          <div className="mt-6 w-full">
            <Link to="/login">
              <Button className="w-full" size="lg">
                Sign in to TaskFlow
              </Button>
            </Link>
          </div>
        </div>
      </AuthLayout>
    );
  }

  return (
    <AuthLayout
      title={tokenState.status === "error" ? "Verification link expired" : "Check your email"}
      subtitle={
        state?.emailMasked
          ? `We sent a verification link to ${state.emailMasked}.`
          : "Verify your email address to activate your TaskFlow account."
      }
      footer={
        <p>
          Need a new account?{" "}
          <Link to="/register" className="font-medium text-brand hover:text-brand-hover">
            Create an account
          </Link>
        </p>
      }
    >
      <div className="space-y-5">
        {tokenState.status === "error" ? (
          <ErrorState title="Could not verify email" message={tokenState.message} />
        ) : (
          <div className="flex items-start gap-3 rounded-lg border border-indigo-100 bg-brand-soft/60 p-4 text-sm text-ink-secondary">
            <MailCheck className="mt-0.5 h-5 w-5 shrink-0 text-brand" aria-hidden="true" />
            <p>
              Open the link in your inbox within 24 hours to activate your account. Check your spam
              folder if you do not see it shortly.
            </p>
          </div>
        )}

        {resendFeedback && (
          <div
            role="status"
            className="rounded-md border border-emerald-200 bg-emerald-50 px-3.5 py-2.5 text-sm text-emerald-800"
          >
            {resendFeedback}
          </div>
        )}

        {resendError && (
          <div
            role="alert"
            className="rounded-md border border-red-200 bg-red-50 px-3.5 py-2.5 text-sm text-red-800"
          >
            {resendError}
          </div>
        )}

        <form onSubmit={handleSubmit(handleResend)} noValidate className="space-y-3">
          {!state?.email && (
            <Input
              label="Account email"
              type="email"
              autoComplete="email"
              placeholder="alex@company.com"
              required
              error={errors.email?.message}
              {...register("email")}
            />
          )}

          <Button
            type="submit"
            variant="secondary"
            isLoading={isSubmitting}
            disabled={cooldown > 0}
            className="w-full"
          >
            {cooldown > 0
              ? `Resend verification email (${cooldown}s)`
              : "Resend verification email"}
          </Button>
        </form>
      </div>
    </AuthLayout>
  );
}
