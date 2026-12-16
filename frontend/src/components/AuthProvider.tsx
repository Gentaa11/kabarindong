"use client";

import {
  createContext,
  useCallback,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";
import type { Session, User } from "@supabase/supabase-js";
import { getCurrentUser } from "@/lib/apiClient";
import { getSupabaseClient, isSupabaseConfigured } from "@/lib/supabase";
import type { UserProfileResponse } from "@/lib/types";

export interface AuthActionResult {
  error: string | null;
  needsEmailConfirmation?: boolean;
}

export interface AuthContextValue {
  user: User | null;
  session: Session | null;
  profile: UserProfileResponse | null;
  profileLoading: boolean;
  loading: boolean;
  isAdmin: boolean;
  configured: boolean;
  refreshProfile: () => Promise<void>;
  signInWithEmail: (
    email: string,
    password: string
  ) => Promise<AuthActionResult>;
  signUpWithEmail: (
    email: string,
    password: string
  ) => Promise<AuthActionResult>;
  signInWithGoogle: () => Promise<AuthActionResult>;
  signOut: () => Promise<void>;
}

export const AuthContext = createContext<AuthContextValue | null>(null);

function extractIsAdminFromMetadata(user: User | null): boolean {
  if (!user) return false;
  const appRole = user.app_metadata?.role;
  const userRole = user.user_metadata?.role;
  return appRole === "admin" || userRole === "admin";
}

function getCallbackUrl(): string {
  if (typeof window === "undefined") {
    return "http://localhost:3000/auth/callback/";
  }
  return `${window.location.origin}/auth/callback/`;
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const configured = isSupabaseConfigured();
  const [session, setSession] = useState<Session | null>(null);
  const [user, setUser] = useState<User | null>(null);
  const [profile, setProfile] = useState<UserProfileResponse | null>(null);
  const [profileLoading, setProfileLoading] = useState<boolean>(false);
  const [loading, setLoading] = useState<boolean>(configured);

  const fetchProfile = useCallback(async (activeSession: Session | null) => {
    if (!activeSession?.access_token) {
      setProfile(null);
      setProfileLoading(false);
      return;
    }
    setProfileLoading(true);
    try {
      const data = await getCurrentUser();
      setProfile(data);
    } catch {
      // Keep profile null gracefully if backend is cold-starting or user email is unverified
      setProfile(null);
    } finally {
      setProfileLoading(false);
    }
  }, []);

  const refreshProfile = useCallback(async () => {
    await fetchProfile(session);
  }, [fetchProfile, session]);

  useEffect(() => {
    if (!configured) {
      setLoading(false);
      return;
    }

    const client = getSupabaseClient();
    let mounted = true;

    client.auth
      .getSession()
      .then(({ data }) => {
        if (!mounted) return;
        const currentSession = data.session ?? null;
        setSession(currentSession);
        setUser(currentSession?.user ?? null);
        setLoading(false);
      })
      .catch(() => {
        if (!mounted) return;
        setLoading(false);
      });

    const {
      data: { subscription },
    } = client.auth.onAuthStateChange((_event, nextSession) => {
      if (!mounted) return;
      setSession(nextSession ?? null);
      setUser(nextSession?.user ?? null);
      setLoading(false);
    });

    return () => {
      mounted = false;
      subscription.unsubscribe();
    };
  }, [configured]);

  useEffect(() => {
    void fetchProfile(session);
  }, [session, fetchProfile]);

  const signInWithEmail = useCallback(
    async (email: string, password: string): Promise<AuthActionResult> => {
      if (!configured) {
        return { error: "Konfigurasi Supabase belum diisi di environment." };
      }
      const { error } = await getSupabaseClient().auth.signInWithPassword({
        email: email.trim(),
        password,
      });
      if (error) {
        return { error: error.message };
      }
      return { error: null };
    },
    [configured]
  );

  const signUpWithEmail = useCallback(
    async (email: string, password: string): Promise<AuthActionResult> => {
      if (!configured) {
        return { error: "Konfigurasi Supabase belum diisi di environment." };
      }
      const { data, error } = await getSupabaseClient().auth.signUp({
        email: email.trim(),
        password,
        options: {
          emailRedirectTo: getCallbackUrl(),
        },
      });
      if (error) {
        return { error: error.message };
      }
      const needsEmailConfirmation = !data.session;
      return { error: null, needsEmailConfirmation };
    },
    [configured]
  );

  const signInWithGoogle = useCallback(async (): Promise<AuthActionResult> => {
    if (!configured) {
      return { error: "Konfigurasi Supabase belum diisi di environment." };
    }
    const { error } = await getSupabaseClient().auth.signInWithOAuth({
      provider: "google",
      options: {
        redirectTo: getCallbackUrl(),
      },
    });
    if (error) {
      return { error: error.message };
    }
    return { error: null };
  }, [configured]);

  const signOut = useCallback(async (): Promise<void> => {
    if (!configured) return;
    setProfile(null);
    await getSupabaseClient().auth.signOut();
  }, [configured]);

  const isAdmin =
    profile?.role === "admin" || extractIsAdminFromMetadata(user);

  const value = useMemo<AuthContextValue>(
    () => ({
      user,
      session,
      profile,
      profileLoading,
      loading,
      isAdmin,
      configured,
      refreshProfile,
      signInWithEmail,
      signUpWithEmail,
      signInWithGoogle,
      signOut,
    }),
    [
      user,
      session,
      profile,
      profileLoading,
      loading,
      isAdmin,
      configured,
      refreshProfile,
      signInWithEmail,
      signUpWithEmail,
      signInWithGoogle,
      signOut,
    ]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
