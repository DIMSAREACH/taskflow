import { useContext } from "react";
import { AuthContext, type AuthContextValue } from "@/features/auth/authContextValue";

export function useAuth(): AuthContextValue {
  return useContext(AuthContext);
}
