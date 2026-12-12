import { z } from "zod";

export const registerFormSchema = z
  .object({
    fullName: z
      .string()
      .trim()
      .min(2, "Full name must be at least 2 characters.")
      .max(100, "Full name must be 100 characters or fewer."),
    email: z.string().trim().email("Enter a valid email address."),
    password: z
      .string()
      .min(12, "Password must be at least 12 characters.")
      .max(128, "Password must be 128 characters or fewer.")
      .refine((val) => /[A-Z]/.test(val), "Password must include at least one uppercase letter.")
      .refine((val) => /[a-z]/.test(val), "Password must include at least one lowercase letter.")
      .refine(
        (val) => /[^A-Za-z]/.test(val),
        "Password must include at least one number or symbol.",
      ),
    confirmPassword: z.string().min(1, "Confirm your password."),
  })
  .refine((data) => data.password === data.confirmPassword, {
    path: ["confirmPassword"],
    message: "Passwords do not match.",
  });

export type RegisterFormValues = z.infer<typeof registerFormSchema>;

export const resendVerificationSchema = z.object({
  email: z.string().trim().email("Enter a valid email address."),
});

export type ResendVerificationFormValues = z.infer<typeof resendVerificationSchema>;

export const loginFormSchema = z.object({
  email: z.string().trim().email("Enter a valid email address."),
  password: z.string().min(1, "Enter your password.").max(128, "Password is too long."),
});

export type LoginFormValues = z.infer<typeof loginFormSchema>;
