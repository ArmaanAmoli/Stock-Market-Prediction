"use client";

import { useEffect, useState } from "react";
import { getQuote, WS_URL } from "@/lib/api";
import { quoteSchema } from "@/types/schemas";
import type { Quote, QuoteConnection } from "@/types/types";

export function useQuoteStream(tickers: string[]) {
  const [quotes, setQuotes] = useState<Record<string, Quote>>({});
  const [connection, setConnection] = useState<QuoteConnection>("connecting");
  const tickerKey = tickers.join(",");

  useEffect(() => {
    const symbols = tickerKey ? tickerKey.split(",") : [];
    if (!symbols.length) return;

    let stopped = false;
    let socket: WebSocket | null = null;
    let attempts = 0;
    let reconnectTimer: number | undefined;
    let fallbackController: AbortController | null = null;

    const connect = () => {
      if (stopped) return;
      socket = new WebSocket(WS_URL);
      socket.onopen = () => {
        attempts = 0;
        setConnection("live");
        for (const ticker of symbols) {
          socket?.send(JSON.stringify({ action: "subscribe", ticker }));
        }
      };
      socket.onmessage = (event) => {
        try {
          const parsed = quoteSchema.safeParse(JSON.parse(String(event.data)));
          if (parsed.success) {
            setQuotes((current) => ({ ...current, [parsed.data.ticker]: parsed.data }));
          }
        } catch {
          // Malformed provider messages are ignored; the last valid quote stays visible.
        }
      };
      socket.onerror = () => socket?.close();
      socket.onclose = () => {
        if (stopped) return;
        attempts += 1;
        setConnection(attempts >= 5 ? "offline" : "reconnecting");
        const delay = Math.min(30_000, 2_000 * 2 ** Math.min(attempts - 1, 4));
        reconnectTimer = window.setTimeout(connect, delay);
      };
    };

    const pollFallback = async () => {
      if (stopped || socket?.readyState === WebSocket.OPEN) return;
      fallbackController?.abort();
      fallbackController = new AbortController();
      const results = await Promise.allSettled(
        symbols.map((ticker) => getQuote(ticker, fallbackController!.signal)),
      );
      if (stopped) return;
      const updates: Record<string, Quote> = {};
      for (const result of results) {
        if (result.status === "fulfilled") updates[result.value.ticker] = result.value;
      }
      if (Object.keys(updates).length) setQuotes((current) => ({ ...current, ...updates }));
    };

    connect();
    const fallbackStart = window.setTimeout(pollFallback, 5_000);
    const fallbackInterval = window.setInterval(pollFallback, 60_000);
    return () => {
      stopped = true;
      window.clearTimeout(reconnectTimer);
      window.clearTimeout(fallbackStart);
      window.clearInterval(fallbackInterval);
      fallbackController?.abort();
      if (socket) {
        socket.onclose = null;
        socket.close();
      }
    };
  }, [tickerKey]);

  return { quotes, connection };
}
