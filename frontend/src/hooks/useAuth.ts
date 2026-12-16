"use client";

import { useContext } from "react";
import { AuthContext, type AuthContextValue } from "@/components/AuthProvider";

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth harus dipanggil di dalam <AuthProvider>.");
  }
  return ctx;
}
