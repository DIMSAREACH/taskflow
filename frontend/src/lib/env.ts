import { z } from "zod";

const apiBaseUrlSchema = z
  .string()
  .trim()
  .min(1, "VITE_API_BASE_URL must not be empty.")
  .refine(
    (value) => value.startsWith("/") || value.startsWith("http://") || value.startsWith("https://"),
    "VITE_API_BASE_URL must be a relative path starting with '/' or an http(s) URL.",
  );

export const frontendEnvSchema = z.object({
  VITE_API_BASE_URL: apiBaseUrlSchema.default("/api/v1"),
  VITE_APP_NAME: z.string().trim().min(1).default("TaskFlow"),
  VITE_ENVIRONMENT: z.enum(["development", "test", "staging", "production"]).default("development"),
});

export type FrontendEnv = z.infer<typeof frontendEnvSchema>;

export function parseFrontendEnv(rawEnv: Record<string, unknown>): FrontendEnv {
  const normalized = {
    VITE_API_BASE_URL:
      typeof rawEnv.VITE_API_BASE_URL === "string" && rawEnv.VITE_API_BASE_URL.trim() !== ""
        ? rawEnv.VITE_API_BASE_URL
        : undefined,
    VITE_APP_NAME:
      typeof rawEnv.VITE_APP_NAME === "string" && rawEnv.VITE_APP_NAME.trim() !== ""
        ? rawEnv.VITE_APP_NAME
        : undefined,
    VITE_ENVIRONMENT:
      typeof rawEnv.VITE_ENVIRONMENT === "string" && rawEnv.VITE_ENVIRONMENT.trim() !== ""
        ? rawEnv.VITE_ENVIRONMENT
        : undefined,
  };

  const result = frontendEnvSchema.safeParse(normalized);
  if (!result.success) {
    const details = result.error.issues
      .map((issue) => `${issue.path.join(".") || "env"}: ${issue.message}`)
      .join("; ");
    throw new Error(`Invalid frontend environment configuration: ${details}`);
  }
  return result.data;
}

export const env: FrontendEnv = parseFrontendEnv(import.meta.env ?? {});
