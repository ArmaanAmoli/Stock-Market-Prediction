"use client";

import { useMemo, useState } from "react";
import { inr, shortTicker, signed } from "@/lib/format";
import type { Quote, QuoteConnection, Stock } from "@/types/types";
import { Badge, cx } from "@/components/ui";

interface Props {
  stocks: Stock[];
  quotes: Record<string, Quote>;
  selected: string | null;
  connection: QuoteConnection;
  onSelect: (ticker: string) => void;
}

export function Watchlist({ stocks, quotes, selected, connection, onSelect }: Props) {
  const [query, setQuery] = useState("");
  const filtered = useMemo(() => {
    const needle = query.trim().toLowerCase();
    return stocks.filter((stock) => !needle || `${stock.ticker} ${stock.company} ${stock.sector}`.toLowerCase().includes(needle));
  }, [query, stocks]);

  return (
    <aside className="flex h-full flex-col overflow-hidden rounded-3xl border border-white/10 bg-slate-900/65">
      <div className="border-b border-white/10 p-5">
        <div className="flex items-center justify-between gap-3">
          <div><p className="text-[11px] font-bold uppercase tracking-[0.18em] text-slate-500">NSE universe</p><h2 className="mt-1 font-semibold text-white">Watchlist <span className="text-slate-500">/ {stocks.length}</span></h2></div>
          <Badge tone={connection === "live" ? "emerald" : connection === "offline" ? "rose" : "amber"}>
            <span className={cx("size-1.5 rounded-full", connection === "live" ? "bg-emerald-400" : "bg-amber-400")} />
            {connection === "live" ? "30s stream" : connection === "offline" ? "offline" : "connecting"}
          </Badge>
        </div>
        <label className="relative mt-4 block">
          <span className="sr-only">Search stocks</span>
          <svg className="pointer-events-none absolute left-3 top-3 size-4 text-slate-500" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>
          <input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Search symbol or company" className="w-full rounded-xl border border-white/10 bg-slate-950/60 py-2.5 pl-10 pr-3 text-sm text-white outline-none transition placeholder:text-slate-600 focus:border-sky-500/50 focus:ring-2 focus:ring-sky-500/10" />
        </label>
      </div>
      <div className="max-h-[690px] flex-1 overflow-y-auto p-2 xl:max-h-[calc(100vh-270px)]">
        {filtered.map((stock) => {
          const quote = quotes[stock.ticker];
          const positive = (quote?.change ?? 0) >= 0;
          return (
            <button type="button" key={stock.ticker} onClick={() => onSelect(stock.ticker)} className={cx("group mb-1 w-full rounded-2xl border p-3.5 text-left transition", selected === stock.ticker ? "border-sky-500/40 bg-sky-500/10 shadow-lg shadow-sky-950/20" : "border-transparent hover:border-white/10 hover:bg-white/[0.035]")} aria-pressed={selected === stock.ticker}>
              <div className="flex items-start justify-between gap-3">
                <div className="min-w-0"><div className="flex items-center gap-2"><span className={cx("font-mono text-sm font-bold", selected === stock.ticker ? "text-sky-300" : "text-slate-200")}>{shortTicker(stock.ticker)}</span>{stock.baseline_outperformed_models && <span className="text-amber-400" title="Persistence outperformed ML in development">△</span>}</div><p className="mt-1 truncate text-xs text-slate-500">{stock.company}</p></div>
                <div className="shrink-0 text-right">{quote ? <><p className="font-mono text-sm font-medium text-slate-100">{inr(quote.currentPrice)}</p><p className={cx("mt-1 font-mono text-[11px]", positive ? "text-emerald-400" : "text-rose-400")}>{signed(quote.percentChange, "%")}</p></> : <p className="text-xs text-slate-600">Awaiting quote</p>}</div>
              </div>
            </button>
          );
        })}
        {!filtered.length && <p className="p-8 text-center text-sm text-slate-500">No stocks match “{query}”.</p>}
      </div>
      <p className="border-t border-white/10 px-5 py-3 text-[10px] leading-4 text-slate-600">△ Baseline caution · Quotes are best-effort Yahoo data, not exchange-real-time.</p>
    </aside>
  );
}
