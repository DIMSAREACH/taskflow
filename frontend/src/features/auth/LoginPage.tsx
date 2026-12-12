import { useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { AlertCircle, Info, MailWarning } from "lucide-react";
import { AuthLayout, Button, Input } from "@/components";
import { ApiError } from "@/lib/api";
import { loginAccount } from "@/features/auth/api";
import { loginFormSchema, type LoginFormValues } from "@/features/auth/schemas";
import { useAuth } from "@/features/auth/useAuth";

interface LoginLocationState {
  from?: string;
}

function getSafeRedirectPath(candidate: unknown): string {
  if (typeof candidate === "string" && candidate.startsWith("/") && !candidate.startsWith("//")) {
    return candidate;
  }
  return "/";
}

export function LoginPage() {
  const navigate = useNavigate();
  const location = useLocation();
  const { setSession } = useAuth();
  const [submitError, setSubmitError] = useState<{ code: string; message: string } | null>(null);
  const [recoveryNotice, setRecoveryNotice] = useState(false);

  const locationState = (location.state as LoginLocationState | null) ?? null;
  const redirectTo = getSafeRedirectPath(locationState?.from);

  const {
    register,
    handleSubmit,
    getValues,
    formState: { errors, isSubmitting },
  } = useForm<LoginFormValues>({
    resolver: zodResolver(loginFormSchema),
    defaultValues: {
      email: "",
      password: "",
    },
  });

  const onSubmit = async (values: LoginFormValues) => {
    setSubmitError(null);
    setRecoveryNotice(false);
    try {
      const result = await loginAccount({
        email: values.email.trim().toLowerCase(),
        password: values.password,
      });
      setSession(result);
      navigate(redirectTo, { replace: true });
    } catch (error) {
      if (error instanceof ApiError) {
        setSubmitError({ code: error.code, message: error.message });
      } else {
        setSubmitError({
          code: "NETWORK_ERROR",
          message: "Unable to sign in right now. Please try again.",
        });
      }
    }
  };

  const enteredEmail = getValues("email").trim().toLowerCase();

  return (
    <AuthLayout
      title="Sign in to TaskFlow"
      subtitle="Plan smarter. Work together. Deliver faster."
      footer={
        <p>
          New to TaskFlow?{" "}
          <Link to="/register" className="font-medium text-brand hover:text-brand-hover">
            Create an account
          </Link>
        </p>
      }
    >
      <form onSubmit={handleSubmit(onSubmit)} noValidate className="space-y-4">
        {submitError && submitError.code === "EMAIL_NOT_VERIFIED" && (
          <div
            role="alert"
            className="space-y-2 rounded-md border border-amber-200 bg-amber-50 px-3.5 py-3 text-sm text-amber-900"
          >
            <div className="flex items-start gap-2.5">
              <MailWarning
                className="mt-0.5 h-4 w-4 shrink-0 text-semantic-warning"
                aria-hidden="true"
              />
              <span>{submitError.message}</span>
            </div>
            <div>
              <Link
                to="/verify-email"
                state={enteredEmail ? { email: enteredEmail } : undefined}
                className="font-medium text-brand underline hover:text-brand-hover"
              >
                Verify your email or resend link
              </Link>
            </div>
          </div>
        )}

        {submitError && submitError.code !== "EMAIL_NOT_VERIFIED" && (
          <div
            role="alert"
            className="flex items-start gap-2.5 rounded-md border border-red-200 bg-red-50 px-3.5 py-2.5 text-sm text-red-800"
          >
            <AlertCircle
              className="mt-0.5 h-4 w-4 shrink-0 text-semantic-danger"
              aria-hidden="true"
            />
            <span>{submitError.message}</span>
          </div>
        )}

        {recoveryNotice && (
          <div
            role="status"
            className="flex items-start gap-2.5 rounded-md border border-indigo-100 bg-brand-soft/60 px-3.5 py-2.5 text-sm text-ink-secondary"
          >
            <Info className="mt-0.5 h-4 w-4 shrink-0 text-brand" aria-hidden="true" />
            <span>
              Self-service password reset is coming in account recovery. Contact your workspace
              administrator if you need immediate assistance.
            </span>
          </div>
        )}

        <Input
          label="Work email"
          type="email"
          autoComplete="email"
          placeholder="alex@company.com"
          required
          error={errors.email?.message}
          {...register("email")}
        />

        <div className="space-y-1.5">
          <Input
            label="Password"
            type="password"
            autoComplete="current-password"
            placeholder="Enter your password"
            required
            showPasswordToggle
            error={errors.password?.message}
            {...register("password")}
          />
          <div className="flex justify-end">
            <button
              type="button"
              onClick={() => setRecoveryNotice(true)}
              className="text-xs font-medium text-brand hover:text-brand-hover"
            >
              Forgot password?
            </button>
          </div>
        </div>

        <Button type="submit" isLoading={isSubmitting} className="w-full" size="lg">
          Sign in
        </Button>
      </form>
    </AuthLayout>
  );
}
