import type { ReactNode } from "react";
import { Link } from "react-router-dom";
import { env } from "@/lib/env";

export interface AuthLayoutProps {
  title: string;
  subtitle: string;
  children: ReactNode;
  footer?: ReactNode;
}

export function AuthLayout({ title, subtitle, children, footer }: AuthLayoutProps) {
  return (
    <div className="flex min-h-screen flex-col items-center justify-center bg-canvas px-4 py-10 text-ink-primary">
      <div className="w-full max-w-md space-y-6">
        <div className="text-center">
          <Link to="/" className="inline-flex items-center gap-2.5">
            <span
              aria-hidden="true"
              className="flex h-10 w-10 items-center justify-center rounded-lg bg-brand text-base font-bold text-white shadow-sm"
            >
              TF
            </span>
            <span className="text-xl font-semibold tracking-tight text-ink-primary">
              {env.VITE_APP_NAME}
            </span>
          </Link>
          <h1 className="mt-5 text-2xl font-semibold tracking-tight text-ink-primary">{title}</h1>
          <p className="mt-1.5 text-sm text-ink-secondary">{subtitle}</p>
        </div>

        <main className="rounded-xl border border-line bg-surface p-6 shadow-sm sm:p-7">
          {children}
        </main>

        {footer && <div className="text-center text-sm text-ink-secondary">{footer}</div>}
      </div>
    </div>
  );
}
