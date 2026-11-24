"use client";

import { useEffect, useRef, useState } from "react";
import { CandlestickSeries, ColorType, createChart, CrosshairMode } from "lightweight-charts";
import type { CandlestickData, IChartApi, IPriceLine, ISeriesApi, Time, UTCTimestamp } from "lightweight-charts";
import { BarChart3 } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Card } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { ToggleGroup, ToggleGroupItem } from "@/components/ui/toggle-group";
import { ErrorState } from "@/components/research/error-state";
import { getHistory } from "@/lib/api";
import { inr, shortTicker } from "@/lib/format";
import { cn } from "@/lib/utils";
import type { ChartInterval, Quote } from "@/types/types";

const INTERVALS: Array<{ value: ChartInterval; label: string; note: string }> = [
  { value: "1h", label: "1H", note: "Hourly · 2Y" },
  { value: "1d", label: "1D", note: "Daily · 2Y" },
  { value: "1wk", label: "1W", note: "Weekly · 5Y" },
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
      height: 390,
      layout: {
        background: { type: ColorType.Solid, color: "transparent" },
        textColor: "#71717a",
        fontFamily: "'JetBrains Mono Variable', monospace",
        fontSize: 10,
      },
      grid: {
        vertLines: { color: "rgba(255,255,255,0.035)" },
        horzLines: { color: "rgba(255,255,255,0.035)" },
      },
      crosshair: { mode: CrosshairMode.Normal },
      rightPriceScale: { borderColor: "rgba(255,255,255,0.08)" },
      timeScale: {
        borderColor: "rgba(255,255,255,0.08)",
        timeVisible: interval === "1h",
        secondsVisible: false,
        rightOffset: 4,
        barSpacing: interval === "1h" ? 5 : 7,
      },
      localization: { priceFormatter: (price: number) => inr(price) },
    });
    const series = chart.addSeries(CandlestickSeries, {
      upColor: "#10b981",
      downColor: "#f87171",
      borderVisible: false,
      wickUpColor: "#10b981",
      wickDownColor: "#f87171",
      priceLineColor: "#60a5fa",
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
          const time = interval === "1h" ? Math.floor(Date.parse(row.Date) / 1000) as UTCTimestamp : row.Date.slice(0, 10);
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
      priceLineRef.current = series.createPriceLine({ price: predictedPrice, color: "#60a5fa", lineWidth: 2, lineStyle: 2, axisLabelVisible: true, title: "Forecast" });
    }
  }, [predictedPrice, ticker, barCount, interval]);

  const active = INTERVALS.find((item) => item.value === interval)!;
  return (
    <Card className="overflow-hidden">
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-border px-4 py-3">
        <div className="flex items-center gap-3"><BarChart3 className="size-4 text-muted-foreground" /><div><div className="flex items-center gap-2"><h2 className="text-sm font-semibold">Price history</h2><Badge variant="outline">{active.note}</Badge></div><p className="mt-0.5 text-xs text-muted-foreground">{shortTicker(ticker)} · {company}</p></div></div>
        <div className="flex items-center gap-3">
          {quote && <div className="hidden text-right sm:block"><p className="font-mono text-xs">{inr(quote.currentPrice)}</p><p className={cn("font-mono text-[10px]", quote.change >= 0 ? "text-emerald-400" : "text-red-400")}>{quote.percentChange >= 0 ? "+" : ""}{quote.percentChange.toFixed(2)}%</p></div>}
          <ToggleGroup type="single" value={interval} onValueChange={(value) => { if (value) setIntervalValue(value as ChartInterval); }} aria-label="Chart interval">{INTERVALS.map((item) => <ToggleGroupItem key={item.value} value={item.value} aria-label={item.label}>{item.label}</ToggleGroupItem>)}</ToggleGroup>
        </div>
      </div>
      <div className="relative h-[390px]">
        <div ref={containerRef} className="size-full" role="group" aria-roledescription="interactive chart" aria-label={`${company} ${active.note} candlestick chart`} />
        {loading && <div className="absolute inset-0 grid place-items-center bg-background/85"><div className="w-full max-w-sm p-6"><Skeleton className="h-4 w-36" /><Skeleton className="mt-4 h-64" /><p className="mt-3 text-center text-xs text-muted-foreground">Loading completed {active.label} bars…</p></div></div>}
        {error && !loading && <div className="absolute inset-0 grid place-items-center bg-background p-5"><ErrorState title="Chart unavailable" message={error} onRetry={() => setRetryKey((key) => key + 1)} /></div>}
      </div>
      <div className="flex flex-wrap justify-between gap-2 border-t border-border px-4 py-2.5 text-[10px] text-muted-foreground"><span>{barCount.toLocaleString("en-IN")} completed bars</span><span>Dashed blue line: research forecast</span></div>
    </Card>
  );
}
