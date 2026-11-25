"use client";

import { useEffect, useRef, useState } from "react";
import { CandlestickSeries, ColorType, createChart, CrosshairMode } from "lightweight-charts";
import type { CandlestickData, IChartApi, IPriceLine, ISeriesApi, Time, UTCTimestamp } from "lightweight-charts";
import { getHistory } from "@/lib/api";
import { inr, shortTicker } from "@/lib/format";
import type { ChartInterval, Quote } from "@/types/types";
import { Badge, Card, ErrorState, Skeleton, cx } from "@/components/ui";

const INTERVALS: Array<{ value: ChartInterval; label: string; note: string }> = [
  { value: "1h", label: "1H", note: "Hourly · 2 years" },
  { value: "1d", label: "1D", note: "Daily · 2 years" },
  { value: "1wk", label: "1W", note: "Weekly · 5 years" },
];

export function StockChart({ ticker, company, quote, predictedPrice }: { ticker: string; company: string; quote?: Quote; predictedPrice?: number }) {
  const containerRef = useRef<HTMLDivElement>(null);
  const chartRef = useRef<IChartApi | null>(null);
  const seriesRef = useRef<ISeriesApi<"Candlestick"> | null>(null);
  const priceLineRef = useRef<IPriceLine | null>(null);
  const [interval, setIntervalValue] = useState<ChartInterval>("1d");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [barCount, setBarCount] = useState(0);
  const [retryKey, setRetryKey] = useState(0);

  useEffect(() => {
    if (!containerRef.current) return;
    const chart = createChart(containerRef.current, {
      autoSize: true,
      height: 410,
      layout: {
        background: { type: ColorType.Solid, color: "transparent" },
        textColor: "#7c8aa5",
        fontFamily: "ui-monospace, SFMono-Regular, Menlo, monospace",
        fontSize: 11,
      },
      grid: {
        vertLines: { color: "rgba(148,163,184,0.055)" },
        horzLines: { color: "rgba(148,163,184,0.055)" },
      },
      crosshair: { mode: CrosshairMode.Normal },
      rightPriceScale: { borderColor: "rgba(148,163,184,0.12)" },
      timeScale: {
        borderColor: "rgba(148,163,184,0.12)",
        timeVisible: interval === "1h",
        secondsVisible: false,
        rightOffset: 5,
        barSpacing: interval === "1h" ? 5 : 7,
      },
      localization: { priceFormatter: (price: number) => inr(price) },
    });
    const series = chart.addSeries(CandlestickSeries, {
      upColor: "#34d399",
      downColor: "#fb7185",
      borderVisible: false,
      wickUpColor: "#34d399",
      wickDownColor: "#fb7185",
      priceLineColor: "#38bdf8",
      priceLineStyle: 2,
    });
    chartRef.current = chart;
    seriesRef.current = series;
    return () => {
      priceLineRef.current = null;
      seriesRef.current = null;
      chartRef.current = null;
      chart.remove();
    };
  }, [interval]);

  useEffect(() => {
    const controller = new AbortController();
    const load = async () => {
      setLoading(true);
      setError(null);
      try {
        const rows = await getHistory(ticker, interval, controller.signal);
        if (controller.signal.aborted) return;
        const byTime = new Map<Time, CandlestickData<Time>>();
        for (const row of [...rows].sort((a, b) => Date.parse(a.Date) - Date.parse(b.Date))) {
          const time = interval === "1h"
            ? Math.floor(Date.parse(row.Date) / 1000) as UTCTimestamp
            : row.Date.slice(0, 10);
          byTime.set(time, { time, open: row.Open, high: row.High, low: row.Low, close: row.Close });
        }
        const candles = [...byTime.values()];
        if (!candles.length) throw new Error("No complete historical bars were returned.");
        seriesRef.current?.setData(candles);
        chartRef.current?.timeScale().fitContent();
        setBarCount(candles.length);
      } catch (caught) {
        if (caught instanceof DOMException && caught.name === "AbortError") return;
        setError(caught instanceof Error ? caught.message : "Historical data could not be loaded.");
        setBarCount(0);
      } finally {
        if (!controller.signal.aborted) setLoading(false);
      }
    };
    void load();
    return () => controller.abort();
  }, [ticker, interval, retryKey]);

  useEffect(() => {
    const series = seriesRef.current;
    if (!series) return;
    if (priceLineRef.current) {
      series.removePriceLine(priceLineRef.current);
      priceLineRef.current = null;
    }
    if (predictedPrice && predictedPrice > 0) {
      priceLineRef.current = series.createPriceLine({
        price: predictedPrice,
        color: "#38bdf8",
        lineWidth: 2,
        lineStyle: 2,
        axisLabelVisible: true,
        title: "Research forecast",
      });
    }
  }, [predictedPrice, ticker, barCount, interval]);

  const active = INTERVALS.find((item) => item.value === interval)!;
  return (
    <Card className="overflow-hidden">
      <div className="flex flex-wrap items-start justify-between gap-4 border-b border-white/10 p-5">
        <div><div className="flex items-center gap-3"><h2 className="font-mono text-xl font-bold text-white">{shortTicker(ticker)}</h2><Badge>{active.note}</Badge></div><p className="mt-1 text-sm text-slate-500">{company} · Completed provider bars</p></div>
        <div className="flex items-center gap-4"><div className="text-right">{quote ? <><p className="font-mono text-lg font-semibold text-white">{inr(quote.currentPrice)}</p><p className={cx("text-xs", quote.change >= 0 ? "text-emerald-400" : "text-rose-400")}>{quote.change >= 0 ? "+" : ""}{quote.percentChange.toFixed(2)}% quote</p></> : <p className="text-xs text-slate-600">Quote pending</p>}</div><div className="flex rounded-xl border border-white/10 bg-slate-950/50 p-1">{INTERVALS.map((item) => <button type="button" key={item.value} onClick={() => setIntervalValue(item.value)} className={cx("rounded-lg px-3 py-1.5 text-xs font-semibold transition", interval === item.value ? "bg-sky-500/20 text-sky-300" : "text-slate-500 hover:text-white")} aria-pressed={interval === item.value}>{item.label}</button>)}</div></div>
      </div>
      <div className="relative min-h-[410px] p-2">
        <div ref={containerRef} className="h-[410px] w-full" role="img" aria-label={`${company} ${active.note} candlestick chart`} />
        {loading && <div className="absolute inset-0 grid place-items-center bg-slate-950/65 backdrop-blur-sm"><div className="w-full max-w-sm p-6"><Skeleton className="h-5 w-40" /><Skeleton className="mt-4 h-64" /><p className="mt-4 text-center text-xs text-slate-500">Loading completed {active.label} bars…</p></div></div>}
        {error && !loading && <div className="absolute inset-0 grid place-items-center bg-slate-950/80 p-6"><ErrorState title="Chart unavailable" message={error} onRetry={() => setRetryKey((key) => key + 1)} /></div>}
      </div>
      <div className="flex flex-wrap justify-between gap-2 border-t border-white/10 px-5 py-3 text-[10px] text-slate-600"><span>{barCount.toLocaleString("en-IN")} bars · Null-OHLC rows omitted</span><span>Dashed sky line = forecast, not a traded price</span></div>
    </Card>
  );
}
