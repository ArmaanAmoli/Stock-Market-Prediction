"use client";

import { useEffect, useMemo, useState } from "react";
import { API_URL, ApiError, getHealth, getStocks } from "@/lib/api";
import { inr } from "@/lib/format";
import { useQuoteStream } from "@/hooks/useQuoteStream";
import { useStockResearch } from "@/hooks/useStockResearch";
import type { Health, Stock } from "@/types/types";
import { Badge, Card, ErrorState, Skeleton, cx } from "@/components/ui";
import { Watchlist } from "@/components/watchlist";
import { StockChart } from "@/components/stock-chart";
import { PredictionPanel } from "@/components/prediction-panel";
import { ModelComparison } from "@/components/model-comparison";

function MethodCard({ value, label, detail }: { value: string; label: string; detail: string }) {
  return <div className="rounded-2xl border border-white/[0.07] bg-slate-950/30 p-4"><p className="font-mono text-2xl font-semibold text-sky-300">{value}</p><p className="mt-2 text-xs font-semibold text-slate-300">{label}</p><p className="mt-1 text-[11px] leading-5 text-slate-600">{detail}</p></div>;
}

export function Dashboard() {
  const [stocks, setStocks] = useState<Stock[]>([]);
  const [health, setHealth] = useState<Health | null>(null);
  const [selected, setSelected] = useState<string | null>(null);
  const [initialError, setInitialError] = useState<string | null>(null);
  const [initialLoading, setInitialLoading] = useState(true);
  const [initialKey, setInitialKey] = useState(0);
  const [refreshKey, setRefreshKey] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    const load = async () => {
      setInitialLoading(true);
      setInitialError(null);
      const [stockResult, healthResult] = await Promise.allSettled([getStocks(controller.signal), getHealth(controller.signal)]);
      if (controller.signal.aborted) return;
      if (stockResult.status === "fulfilled") {
        const catalog = stockResult.value;
        setStocks(catalog);
        const requested = new URLSearchParams(window.location.search).get("ticker")?.toUpperCase();
        const normalized = requested ? (requested.endsWith(".NS") ? requested : `${requested}.NS`) : null;
        const fallback = catalog.find((stock) => stock.ticker === "RELIANCE.NS") ?? catalog[0];
        setSelected(catalog.find((stock) => stock.ticker === normalized)?.ticker ?? fallback?.ticker ?? null);
      } else {
        setInitialError(stockResult.reason instanceof ApiError ? stockResult.reason.message : "The stock catalog could not be loaded.");
      }
      if (healthResult.status === "fulfilled") setHealth(healthResult.value);
      setInitialLoading(false);
    };
    void load();
    return () => controller.abort();
  }, [initialKey]);

  const tickers = useMemo(() => stocks.map((stock) => stock.ticker), [stocks]);
  const selectedStock = useMemo(() => stocks.find((stock) => stock.ticker === selected) ?? null, [stocks, selected]);
  const { quotes, connection } = useQuoteStream(tickers);
  const research = useStockResearch(selected, refreshKey);
  const baselineCautions = stocks.filter((stock) => stock.baseline_outperformed_models).length;

  const selectStock = (ticker: string) => {
    setSelected(ticker);
    window.history.replaceState(null, "", `/?ticker=${encodeURIComponent(ticker)}`);
  };
  const refresh = () => setRefreshKey((key) => key + 1);

  return (
    <div className="min-h-screen overflow-hidden bg-slate-950 text-slate-100">
      <div className="pointer-events-none fixed inset-0 bg-[radial-gradient(circle_at_15%_-10%,rgba(14,165,233,0.13),transparent_35%),radial-gradient(circle_at_90%_10%,rgba(16,185,129,0.07),transparent_28%)]" />
      <header className="relative border-b border-white/[0.07] bg-slate-950/70 backdrop-blur-xl">
        <div className="mx-auto flex max-w-[1700px] flex-wrap items-center justify-between gap-4 px-4 py-4 sm:px-6 lg:px-8">
          <div className="flex items-center gap-3"><div className="grid size-10 place-items-center rounded-2xl border border-sky-400/20 bg-sky-500/10 text-sky-300 shadow-lg shadow-sky-950/30"><svg className="size-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M4 17 9 12l3 3 7-9"/><path d="M15 6h4v4"/></svg></div><div><div className="flex items-center gap-2"><span className="text-lg font-bold tracking-tight text-white">MarketLens</span><Badge tone="sky">NSE Lab</Badge></div><p className="text-[10px] uppercase tracking-[0.2em] text-slate-600">Classical ML research console</p></div></div>
          <div className="flex flex-wrap items-center gap-3 text-xs"><span className="hidden font-mono text-slate-600 md:inline">Experiment {health ? health.experiment_id.slice(0, 8) : "loading…"}</span><a href={`${API_URL}/docs`} target="_blank" rel="noreferrer" className="rounded-full border border-white/10 px-4 py-2 font-medium text-slate-300 transition hover:border-sky-500/30 hover:text-sky-300">API docs ↗</a></div>
        </div>
      </header>

      <main className="relative mx-auto max-w-[1700px] px-4 py-8 sm:px-6 lg:px-8">
        <div className="mb-8 flex flex-wrap items-end justify-between gap-6">
          <div className="max-w-3xl"><p className="text-xs font-bold uppercase tracking-[0.24em] text-emerald-400">Next-day prices, without the hype</p><h1 className="mt-3 text-3xl font-semibold tracking-[-0.035em] text-white sm:text-4xl">Forecasts are only useful when their <span className="text-sky-300">limitations are visible.</span></h1><p className="mt-4 max-w-2xl text-sm leading-6 text-slate-400">Explore 15 NSE stocks, 90 evaluated stock-model combinations, chronological test results, empirical uncertainty, and an honest comparison with the simplest baseline.</p></div>
          <div className="grid grid-cols-3 gap-5 rounded-2xl border border-white/[0.07] bg-slate-900/50 px-5 py-4 text-center"><div><p className="font-mono text-xl font-semibold text-white">15</p><p className="mt-1 text-[10px] uppercase tracking-wider text-slate-600">Stocks</p></div><div><p className="font-mono text-xl font-semibold text-white">90</p><p className="mt-1 text-[10px] uppercase tracking-wider text-slate-600">Models</p></div><div><p className="font-mono text-xl font-semibold text-amber-300">{baselineCautions || "—"}</p><p className="mt-1 text-[10px] uppercase tracking-wider text-slate-600">OOF cautions</p></div></div>
        </div>

        {initialError && <div className="mb-6"><ErrorState title="Dashboard could not start" message={initialError} onRetry={() => setInitialKey((key) => key + 1)} /></div>}
        {initialLoading && <div className="grid gap-6 xl:grid-cols-[320px_minmax(0,1fr)]"><Skeleton className="h-[720px]" /><div className="space-y-6"><Skeleton className="h-[490px]" /><Skeleton className="h-[560px]" /></div></div>}

        {!initialLoading && !initialError && selectedStock && <>
          <div className="grid items-start gap-6 xl:grid-cols-[320px_minmax(0,1fr)]">
            <div className="xl:sticky xl:top-6"><Watchlist stocks={stocks} quotes={quotes} selected={selected} connection={connection} onSelect={selectStock} /></div>
            <div className="min-w-0 space-y-6">
              <div className="flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-white/[0.07] bg-slate-900/45 px-5 py-4">
                <div><div className="flex items-center gap-2"><p className="text-sm font-semibold text-white">{selectedStock.company}</p><Badge>{selectedStock.sector}</Badge></div><p className="mt-1 text-xs text-slate-500">{selectedStock.ticker} · INR · {selectedStock.champion_label}</p></div>
                <div className="flex items-center gap-4"><div className="text-right">{quotes[selectedStock.ticker] ? <><p className="font-mono text-lg text-white">{inr(quotes[selectedStock.ticker].currentPrice)}</p><p className={cx("text-[10px]", quotes[selectedStock.ticker].change >= 0 ? "text-emerald-400" : "text-rose-400")}>Best-effort live quote</p></> : <p className="text-xs text-slate-600">Waiting for quote</p>}</div><button type="button" onClick={refresh} disabled={research.loading} className="inline-flex items-center gap-2 rounded-xl border border-sky-500/20 bg-sky-500/10 px-4 py-2 text-xs font-semibold text-sky-300 transition hover:bg-sky-500/20 disabled:cursor-wait disabled:opacity-50"><span className={research.loading ? "animate-spin" : ""}>↻</span> Refresh research</button></div>
              </div>
              <StockChart key={selectedStock.ticker} ticker={selectedStock.ticker} company={selectedStock.company} quote={quotes[selectedStock.ticker]} predictedPrice={research.prediction?.predicted_close} />
              <PredictionPanel prediction={research.prediction} loading={research.loading} error={research.predictionError} onRetry={refresh} />
              <ModelComparison data={research.models} loading={research.loading} error={research.modelsError} onRetry={refresh} />
            </div>
          </div>

          <Card className="mt-8 p-6">
            <div className="flex flex-wrap items-end justify-between gap-3"><div><p className="text-[11px] font-bold uppercase tracking-[0.2em] text-sky-400">Research protocol</p><h2 className="mt-2 text-xl font-semibold text-white">One shared pipeline, no test-set shortcuts</h2></div><p className="font-mono text-[10px] text-slate-600">Snapshot {health?.snapshot_id.slice(0, 8) ?? "—"}</p></div>
            <div className="mt-6 grid gap-3 sm:grid-cols-2 lg:grid-cols-5"><MethodCard value="10y" label="Frozen adjusted history" detail="Checksummed yfinance OHLCV snapshots" /><MethodCard value="38" label="Causal features" detail="Price, technical, candle, volume, calendar" /><MethodCard value="5" label="Chronological folds" detail="Development-only TimeSeriesSplit tuning" /><MethodCard value="20%" label="Untouched test" detail="No tuning or champion selection" /><MethodCard value="4" label="Model LRU" detail="Lazy inference; no startup training" /></div>
          </Card>
        </>}

        <footer className="mt-8 flex flex-wrap justify-between gap-4 border-t border-white/[0.07] py-6 text-[11px] leading-5 text-slate-600"><p className="max-w-4xl">Educational minor-project research only. Forecasts and Yahoo quotes are not financial advice, guaranteed prices, or exchange-real-time data. Static NSE calendars can miss exceptional sessions. Persistence frequently outperforms the ML models; review the warnings before interpreting any forecast.</p><p>Next.js · FastAPI · scikit-learn · yfinance</p></footer>
      </main>
    </div>
  );
}
