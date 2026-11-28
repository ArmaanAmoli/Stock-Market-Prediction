"use client";

import { useEffect, useMemo, useState } from "react";
import { BookOpen, FlaskConical, LayoutDashboard } from "lucide-react";
import { AppHeader } from "@/components/research/app-header";
import { BackendWait } from "@/components/research/backend-wait";
import { ErrorState } from "@/components/research/error-state";
import { ForecastKpis } from "@/components/research/forecast-kpis";
import { MethodologyPanel } from "@/components/research/methodology-panel";
import { ModelComparison } from "@/components/model-comparison";
import { PredictionPanel } from "@/components/prediction-panel";
import { StockChart } from "@/components/stock-chart";
import { Watchlist } from "@/components/watchlist";
import { Badge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/skeleton";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { TooltipProvider } from "@/components/ui/tooltip";
import { useBackendConnection } from "@/hooks/useBackendConnection";
import { useQuoteStream } from "@/hooks/useQuoteStream";
import { useStockResearch } from "@/hooks/useStockResearch";
import { BASE_PATH } from "@/lib/base-path";
import { inr, shortTicker, signed } from "@/lib/format";
import { cn } from "@/lib/utils";

export function Dashboard() {
  const { status: backendStatus, stocks, health, error: backendError, elapsedSeconds, attempt, blocked, retry } = useBackendConnection();
  const [selected, setSelected] = useState<string | null>(null);
  const [selectionResolved, setSelectionResolved] = useState(false);
  const [activeTab, setActiveTab] = useState("overview");
  const [refreshKey, setRefreshKey] = useState(0);

  useEffect(() => {
    if (selectionResolved || !stocks.length) return;
    const resolveSelection = async () => {
      const requested = new URLSearchParams(window.location.search).get("ticker")?.toUpperCase();
      const normalized = requested ? (requested.endsWith(".NS") ? requested : `${requested}.NS`) : null;
      const fallback = stocks.find((stock) => stock.ticker === "RELIANCE.NS") ?? stocks[0];
      setSelected(stocks.find((stock) => stock.ticker === normalized)?.ticker ?? fallback?.ticker ?? null);
      setSelectionResolved(true);
    };
    void resolveSelection();
  }, [stocks, selectionResolved]);

  const tickers = useMemo(() => stocks.map((stock) => stock.ticker), [stocks]);
  const selectedStock = useMemo(() => stocks.find((stock) => stock.ticker === selected) ?? null, [stocks, selected]);
  const { quotes, connection } = useQuoteStream(tickers);
  const research = useStockResearch(selected, refreshKey);
  const baselineCautions = stocks.filter((stock) => stock.baseline_outperformed_models).length;

  const selectStock = (ticker: string) => {
    setSelected(ticker);
    setActiveTab("overview");
    window.history.replaceState(null, "", `${BASE_PATH}/?ticker=${encodeURIComponent(ticker)}`);
  };
  const refresh = () => setRefreshKey((key) => key + 1);

  return (
    <TooltipProvider delayDuration={250}>
      <div className="min-h-screen bg-background text-foreground">
        <AppHeader stocks={stocks} health={health} quotes={quotes} connection={connection} selected={selected} backendStatus={backendStatus} backendBlocked={blocked} onSelect={selectStock} onRefresh={refresh} onShowOverview={() => setActiveTab("overview")} onShowMethodology={() => setActiveTab("methodology")} />
        <div className="lg:grid lg:grid-cols-[272px_minmax(0,1fr)]">
          <div className="hidden lg:block"><div className="sticky top-14 h-[calc(100vh-3.5rem)] border-r border-border"><Watchlist stocks={stocks} quotes={quotes} selected={selected} connection={connection} onSelect={selectStock} /></div></div>
          <main className="min-w-0">
            <div className="mx-auto w-full max-w-[1500px] p-4 sm:p-6">
              {backendStatus === "offline" && <ErrorState title="Backend unavailable" message={backendError ?? "The research API could not be reached."} onRetry={retry} />}
              {(backendStatus === "connecting" || backendStatus === "warming") && <BackendWait phase={backendStatus} elapsedSeconds={elapsedSeconds} attempt={attempt} blocked={blocked} />}
              {backendStatus === "online" && !selectedStock && <div className="space-y-5"><div><Skeleton className="h-3 w-28" /><Skeleton className="mt-3 h-8 w-64" /><Skeleton className="mt-2 h-3 w-52" /></div><ForecastKpis prediction={null} loading /><div className="grid gap-4 xl:grid-cols-[minmax(0,1fr)_340px]"><Skeleton className="h-[470px]" /><Skeleton className="h-[470px]" /></div></div>}

              {backendStatus === "online" && selectedStock && <>
                <section className="mb-5 flex flex-wrap items-end justify-between gap-4" aria-labelledby="instrument-title">
                  <div><p className="mb-2 text-xs text-muted-foreground">Research <span className="mx-1.5">/</span> <span className="font-mono">{shortTicker(selectedStock.ticker)}</span></p><div className="flex flex-wrap items-center gap-2.5"><h1 id="instrument-title" className="text-xl font-semibold tracking-tight sm:text-2xl">{selectedStock.company}</h1><Badge variant="outline">{selectedStock.sector}</Badge></div><p className="mt-1.5 text-xs text-muted-foreground"><span className="font-mono">{selectedStock.ticker}</span> · {selectedStock.champion_label}</p></div>
                  <div className="text-left sm:text-right"><p className="text-[10px] uppercase tracking-wide text-muted-foreground">Best-effort quote</p>{quotes[selectedStock.ticker] ? <div className="mt-1 flex items-center gap-2 sm:justify-end"><span className="font-mono text-lg font-semibold">{inr(quotes[selectedStock.ticker].currentPrice)}</span><span className={cn("font-mono text-xs", quotes[selectedStock.ticker].change >= 0 ? "text-emerald-400" : "text-red-400")}>{signed(quotes[selectedStock.ticker].percentChange, "%")}</span></div> : <p className="mt-1 text-xs text-muted-foreground">Awaiting provider quote</p>}</div>
                </section>

                <Tabs value={activeTab} onValueChange={setActiveTab}>
                  <TabsList className="grid w-full grid-cols-3 sm:inline-flex">
                    <TabsTrigger value="overview"><LayoutDashboard />Overview</TabsTrigger>
                    <TabsTrigger value="models"><FlaskConical />Models</TabsTrigger>
                    <TabsTrigger value="methodology"><BookOpen />Methodology</TabsTrigger>
                  </TabsList>
                  <TabsContent value="overview" className="space-y-4">
                    <ForecastKpis prediction={research.prediction} loading={research.loading} />
                    <div className="grid items-start gap-4 xl:grid-cols-[minmax(0,1fr)_340px]">
                      <StockChart key={selectedStock.ticker} ticker={selectedStock.ticker} company={selectedStock.company} quote={quotes[selectedStock.ticker]} predictedPrice={research.prediction?.predicted_close} />
                      <PredictionPanel prediction={research.prediction} loading={research.loading} error={research.predictionError} onRetry={refresh} />
                    </div>
                  </TabsContent>
                  <TabsContent value="models"><ModelComparison data={research.models} loading={research.loading} error={research.modelsError} onRetry={refresh} /></TabsContent>
                  <TabsContent value="methodology"><MethodologyPanel health={health} baselineCautions={baselineCautions} /></TabsContent>
                </Tabs>
              </>}
              <footer className="mt-8 border-t border-border py-5 text-[10px] leading-4 text-muted-foreground"><p>Educational research only. Forecasts and Yahoo quotes are not financial advice, guaranteed prices, or exchange-real-time data. Review persistence comparisons and stale-data warnings before interpreting any forecast.</p><p className="mt-1.5 font-mono">Experiment {health?.experiment_id ?? "—"}</p></footer>
            </div>
          </main>
        </div>
      </div>
    </TooltipProvider>
  );
}
