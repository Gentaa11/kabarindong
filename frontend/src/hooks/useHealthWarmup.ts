"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { getHealth } from "@/lib/apiClient";
import type { HealthResponse } from "@/lib/types";

export type HealthWarmupStatus = "checking" | "cold_start" | "ready" | "error";

export interface UseHealthWarmupResult {
  status: HealthWarmupStatus;
  health: HealthResponse | null;
  errorMessage: string | null;
  elapsedMs: number | null;
  retry: () => void;
}

const COLD_START_THRESHOLD_MS = 2_500;
const HEALTH_TIMEOUT_MS = 60_000;

/**
 * Ping `GET /v1/health` saat aplikasi dibuka (TRD §10.2).
 * Jika server Render Free belum merespons dalam > 2,5 detik, tampilkan status `cold_start`.
 */
export function useHealthWarmup(): UseHealthWarmupResult {
  const [status, setStatus] = useState<HealthWarmupStatus>("checking");
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [elapsedMs, setElapsedMs] = useState<number | null>(null);
  const [attempt, setAttempt] = useState<number>(0);
  const abortRef = useRef<AbortController | null>(null);

  const retry = useCallback(() => {
    setAttempt((prev) => prev + 1);
  }, []);

  useEffect(() => {
    abortRef.current?.abort();
    const controller = new AbortController();
    abortRef.current = controller;

    let active = true;
    const startedAt = performance.now();

    setStatus("checking");
    setErrorMessage(null);

    const coldStartTimer = setTimeout(() => {
      if (active) {
        setStatus((current) => (current === "checking" ? "cold_start" : current));
      }
    }, COLD_START_THRESHOLD_MS);

    getHealth({ timeoutMs: HEALTH_TIMEOUT_MS, signal: controller.signal })
      .then((data) => {
        if (!active) return;
        clearTimeout(coldStartTimer);
        setHealth(data);
        setElapsedMs(Math.round(performance.now() - startedAt));
        setStatus("ready");
      })
      .catch((err: unknown) => {
        if (!active || controller.signal.aborted) return;
        clearTimeout(coldStartTimer);
        setElapsedMs(Math.round(performance.now() - startedAt));
        setErrorMessage(
          err instanceof Error
            ? err.message
            : "Server API belum dapat dihubungi."
        );
        setStatus("error");
      });

    return () => {
      active = false;
      clearTimeout(coldStartTimer);
      controller.abort();
    };
  }, [attempt]);

  return { status, health, errorMessage, elapsedMs, retry };
}
