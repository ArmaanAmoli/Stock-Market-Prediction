import { z } from "zod";
import {
  healthSchema,
  historySchema,
  predictionSchema,
  quoteSchema,
  stockModelsSchema,
  stocksSchema,
} from "@/types/schemas";
import type { ChartInterval } from "@/types/types";

export const API_URL = (process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000").replace(/\/$/, "");
export const WS_URL = process.env.NEXT_PUBLIC_WS_URL ?? "ws://127.0.0.1:8000/ws/quote";

export class ApiError extends Error {
  constructor(message: string, public readonly status?: number) {
    super(message);
    this.name = "ApiError";
  }
}

/**
 * A free-tier host that is asleep answers with its spin-up page instead of JSON,
 * so a missing status code is treated the same way as a gateway error.
 */
export function isBackendUnavailable(error: unknown): boolean {
  if (!(error instanceof ApiError)) return false;
  if (error.status === undefined) return true;
  return error.status === 502 || error.status === 503 || error.status === 504;
}

/**
 * A request that never produced a response at all.
 *
 * The dashboard itself is served by GitHub Pages, so if it loaded the machine is
 * online. A cross-origin request that then fails without a status is usually
 * blocked locally: ad blockers and privacy extensions commonly list Render's
 * free-tier `*.onrender.com` hosts. Render's own spin-up page answers with a
 * 503, so the two cases stay distinguishable without probing anything.
 */
export function isBlockedRequest(error: unknown): boolean {
  return error instanceof ApiError && error.status === undefined;
}

async function apiFetch<T>(path: string, schema: z.ZodType<T>, signal?: AbortSignal): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`${API_URL}${path}`, {
      signal,
      cache: "no-store",
      headers: { Accept: "application/json" },
    });
  } catch (error) {
    if (error instanceof DOMException && error.name === "AbortError") throw error;
    throw new ApiError("The research API could not be reached. Check that the backend is running.");
  }

  const payload: unknown = await response.json().catch(() => null);
  if (!response.ok) {
    const detail = z.object({ detail: z.string() }).safeParse(payload);
    throw new ApiError(detail.success ? detail.data.detail : `API request failed (${response.status})`, response.status);
  }
  const parsed = schema.safeParse(payload);
  if (!parsed.success) {
    throw new ApiError("The API returned an unexpected response format.");
  }
  return parsed.data;
}

export function getStocks(signal?: AbortSignal) {
  return apiFetch("/api/v1/stocks", stocksSchema, signal);
}
export function getHealth(signal?: AbortSignal) {
  return apiFetch("/health", healthSchema, signal);
}
export function getStockModels(ticker: string, signal?: AbortSignal) {
  return apiFetch(`/api/v1/stocks/${encodeURIComponent(ticker)}/models`, stockModelsSchema, signal);
}
export function getPrediction(ticker: string, signal?: AbortSignal) {
  return apiFetch(`/api/v1/stocks/${encodeURIComponent(ticker)}/prediction`, predictionSchema, signal);
}
export function getQuote(ticker: string, signal?: AbortSignal) {
  return apiFetch(`/quote?ticker=${encodeURIComponent(ticker)}`, quoteSchema, signal);
}

const HISTORY_REQUESTS: Record<ChartInterval, { period: string; interval: string }> = {
  "1h": { period: "2y", interval: "60m" },
  "1d": { period: "2y", interval: "1d" },
  "1wk": { period: "5y", interval: "1wk" },
};

export function getHistory(ticker: string, interval: ChartInterval, signal?: AbortSignal) {
  const request = HISTORY_REQUESTS[interval];
  const query = new URLSearchParams({ ticker, ...request });
  return apiFetch(`/data?${query}`, historySchema, signal);
}
