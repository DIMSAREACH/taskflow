import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { AlertCircle } from "lucide-react";
import { AuthLayout, Button, Input } from "@/components";
import { ApiError } from "@/lib/api";
import { registerAccount } from "@/features/auth/api";
import { registerFormSchema, type RegisterFormValues } from "@/features/auth/schemas";

export function RegisterPage() {
  const navigate = useNavigate();
  const [submitError, setSubmitError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<RegisterFormValues>({
    resolver: zodResolver(registerFormSchema),
    defaultValues: {
      fullName: "",
      email: "",
      password: "",
      confirmPassword: "",
    },
  });

  const onSubmit = async (values: RegisterFormValues) => {
    setSubmitError(null);
    try {
      const result = await registerAccount({
        full_name: values.fullName,
        email: values.email,
        password: values.password,
      });

      navigate("/verify-email", {
        state: {
          email: values.email.trim().toLowerCase(),
          emailMasked: result.email_masked,
          justRegistered: true,
        },
      });
    } catch (error) {
      if (error instanceof ApiError) {
        setSubmitError(error.message);
      } else {
        setSubmitError("Unable to create your account right now. Please try again.");
      }
    }
  };

  return (
    <AuthLayout
      title="Create your account"
      subtitle="Plan smarter. Work together. Deliver faster."
      footer={
        <p>
          Already have an account?{" "}
          <Link to="/login" className="font-medium text-brand hover:text-brand-hover">
            Sign in
          </Link>
        </p>
      }
    >
      <form onSubmit={handleSubmit(onSubmit)} noValidate className="space-y-4">
        {submitError && (
          <div
            role="alert"
            className="flex items-start gap-2.5 rounded-md border border-red-200 bg-red-50 px-3.5 py-2.5 text-sm text-red-800"
          >
            <AlertCircle
              className="mt-0.5 h-4 w-4 shrink-0 text-semantic-danger"
              aria-hidden="true"
            />
            <span>{submitError}</span>
          </div>
        )}

        <Input
          label="Full name"
          autoComplete="name"
          placeholder="Alex Rivera"
          required
          error={errors.fullName?.message}
          {...register("fullName")}
        />

        <Input
          label="Work email"
          type="email"
          autoComplete="email"
          placeholder="alex@company.com"
          required
          error={errors.email?.message}
          {...register("email")}
        />

        <Input
          label="Password"
          type="password"
          autoComplete="new-password"
          placeholder="At least 12 characters"
          required
          showPasswordToggle
          helpText="Use 12+ characters with uppercase, lowercase, and a number or symbol."
          error={errors.password?.message}
          {...register("password")}
        />

        <Input
          label="Confirm password"
          type="password"
          autoComplete="new-password"
          placeholder="Re-enter your password"
          required
          showPasswordToggle
          error={errors.confirmPassword?.message}
          {...register("confirmPassword")}
        />

        <Button type="submit" isLoading={isSubmitting} className="w-full" size="lg">
          Create account
        </Button>
      </form>
    </AuthLayout>
  );
}
