"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { ApiError, getHealth, getStocks, isBackendUnavailable, isBlockedRequest } from "@/lib/api";
import type { Health, Stock } from "@/types/types";

export type BackendConnectionStatus = "connecting" | "warming" | "online" | "offline";

/** Backoff between attempts; the cumulative budget stays inside two minutes. */
const RETRY_DELAYS_MS = [2_000, 3_000, 5_000, 8_000, 10_000, 15_000, 15_000, 20_000, 20_000, 20_000];
const RETRY_BUDGET_MS = 120_000;

export interface BackendConnection {
  status: BackendConnectionStatus;
  stocks: Stock[];
  health: Health | null;
  error: string | null;
  elapsedSeconds: number;
  attempt: number;
  /** True when the last failure produced no response, which usually means a browser extension. */
  blocked: boolean;
  retry: () => void;
}

function sleep(ms: number, signal: AbortSignal): Promise<void> {
  return new Promise((resolve) => {
    if (signal.aborted) {
      resolve();
      return;
    }
    const onAbort = () => {
      clearTimeout(timer);
      resolve();
    };
    const timer = setTimeout(() => {
      signal.removeEventListener("abort", onAbort);
      resolve();
    }, ms);
    signal.addEventListener("abort", onAbort, { once: true });
  });
}

export function useBackendConnection(): BackendConnection {
  const [status, setStatus] = useState<BackendConnectionStatus>("connecting");
  const [stocks, setStocks] = useState<Stock[]>([]);
  const [health, setHealth] = useState<Health | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [elapsedSeconds, setElapsedSeconds] = useState(0);
  const [attempt, setAttempt] = useState(1);
  const [blocked, setBlocked] = useState(false);
  const [runKey, setRunKey] = useState(0);

  const startedAtRef = useRef(0);

  useEffect(() => {
    const controller = new AbortController();
    const startedAt = Date.now();
    startedAtRef.current = startedAt;
    let attemptNumber = 1;

    const connect = async () => {
      while (!controller.signal.aborted) {
        const [healthResult, stocksResult] = await Promise.allSettled([
          getHealth(controller.signal),
          getStocks(controller.signal),
        ]);
        if (controller.signal.aborted) return;

        if (healthResult.status === "fulfilled" && stocksResult.status === "fulfilled") {
          setHealth(healthResult.value);
          setStocks(stocksResult.value);
          setError(null);
          setBlocked(false);
          setStatus("online");
          return;
        }

        const failure =
          healthResult.status === "rejected"
            ? healthResult.reason
            : stocksResult.status === "rejected"
              ? stocksResult.reason
              : new Error("The research API returned an unexpected response.");
        const unavailable = isBackendUnavailable(failure);
        const blockedRequest = isBlockedRequest(failure);
        setBlocked(blockedRequest);
        const delay = RETRY_DELAYS_MS[Math.min(attemptNumber - 1, RETRY_DELAYS_MS.length - 1)];

        if (!unavailable || Date.now() - startedAt + delay > RETRY_BUDGET_MS) {
          setStatus("offline");
          setError(
            blockedRequest
              ? "The research API could not be reached. A browser extension may be blocking it — disable any ad blocker or privacy extension for this site and try again."
              : unavailable
                ? "The research API did not become available in time. It may still be starting — please try again."
                : failure instanceof ApiError
                  ? failure.message
                  : "The research API could not be reached.",
          );
          return;
        }

        attemptNumber += 1;
        setAttempt(attemptNumber);
        setStatus("warming");
        await sleep(delay, controller.signal);
      }
    };

    void connect();
    return () => {
      controller.abort();
    };
  }, [runKey]);

  useEffect(() => {
    if (status === "online" || status === "offline") return;
    const timer = setInterval(() => {
      setElapsedSeconds(Math.floor((Date.now() - startedAtRef.current) / 1000));
    }, 1_000);
    return () => clearInterval(timer);
  }, [status]);

  const retry = useCallback(() => {
    setElapsedSeconds(0);
    setAttempt(1);
    setError(null);
    setBlocked(false);
    setStatus("connecting");
    setRunKey((key) => key + 1);
  }, []);

  return { status, stocks, health, error, elapsedSeconds, attempt, blocked, retry };
}
