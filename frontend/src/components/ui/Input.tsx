import { forwardRef, useId, useState, type InputHTMLAttributes } from "react";
import { Eye, EyeOff } from "lucide-react";

export interface InputProps extends InputHTMLAttributes<HTMLInputElement> {
  label: string;
  error?: string;
  helpText?: string;
  showPasswordToggle?: boolean;
}

export const Input = forwardRef<HTMLInputElement, InputProps>(function Input(
  {
    id,
    label,
    error,
    helpText,
    required,
    type = "text",
    showPasswordToggle = false,
    className = "",
    ...rest
  },
  ref,
) {
  const generatedId = useId();
  const inputId = id ?? generatedId;
  const errorId = `${inputId}-error`;
  const helpId = `${inputId}-help`;
  const [passwordVisible, setPasswordVisible] = useState(false);

  const isPasswordToggleable = showPasswordToggle && type === "password";
  const effectiveType = isPasswordToggleable && passwordVisible ? "text" : type;

  const describedBy = [error ? errorId : null, helpText && !error ? helpId : null]
    .filter(Boolean)
    .join(" ");

  return (
    <div className="space-y-1.5">
      <label htmlFor={inputId} className="block text-sm font-medium text-ink-primary">
        {label}
        {required && (
          <span className="ml-1 text-semantic-danger" aria-hidden="true">
            *
          </span>
        )}
      </label>

      <div className="relative">
        <input
          ref={ref}
          id={inputId}
          type={effectiveType}
          required={required}
          aria-invalid={error ? true : undefined}
          aria-describedby={describedBy || undefined}
          className={`block w-full rounded-md border bg-surface px-3 py-2 text-sm text-ink-primary placeholder:text-ink-muted shadow-sm transition-colors focus:border-brand focus:outline-none focus:ring-2 focus:ring-brand/20 disabled:cursor-not-allowed disabled:bg-slate-100 ${
            error
              ? "border-semantic-danger focus:border-semantic-danger focus:ring-red-200"
              : "border-line"
          } ${isPasswordToggleable ? "pr-10" : ""} ${className}`.trim()}
          {...rest}
        />

        {isPasswordToggleable && (
          <button
            type="button"
            onClick={() => setPasswordVisible((prev) => !prev)}
            aria-label={
              passwordVisible ? `Hide ${label.toLowerCase()}` : `Show ${label.toLowerCase()}`
            }
            aria-pressed={passwordVisible}
            className="absolute inset-y-0 right-0 flex items-center px-3 text-ink-muted hover:text-ink-primary"
          >
            {passwordVisible ? (
              <EyeOff className="h-4 w-4" aria-hidden="true" />
            ) : (
              <Eye className="h-4 w-4" aria-hidden="true" />
            )}
          </button>
        )}
      </div>

      {helpText && !error && (
        <p id={helpId} className="text-xs text-ink-muted">
          {helpText}
        </p>
      )}

      {error && (
        <p id={errorId} role="alert" className="text-xs font-medium text-semantic-danger">
          {error}
        </p>
      )}
    </div>
  );
});
