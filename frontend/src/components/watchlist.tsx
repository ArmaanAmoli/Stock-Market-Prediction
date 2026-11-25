"use client";

import { useMemo, useState } from "react";
import { Search, TriangleAlert } from "lucide-react";
import { Input } from "@/components/ui/input";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Separator } from "@/components/ui/separator";
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip";
import { inr, shortTicker, signed } from "@/lib/format";
import { cn } from "@/lib/utils";
import type { Quote, QuoteConnection, Stock } from "@/types/types";

interface Props {
  stocks: Stock[];
  quotes: Record<string, Quote>;
  selected: string | null;
  connection: QuoteConnection;
  onSelect: (ticker: string) => void;
  onNavigate?: () => void;
}

export function Watchlist({ stocks, quotes, selected, connection, onSelect, onNavigate }: Props) {
  const [query, setQuery] = useState("");
  const [sector, setSector] = useState("all");
  const sectors = useMemo(() => [...new Set(stocks.map((stock) => stock.sector))].sort(), [stocks]);
  const filtered = useMemo(() => {
    const needle = query.trim().toLowerCase();
    return stocks.filter((stock) => {
      const matchesSector = sector === "all" || stock.sector === sector;
      const matchesQuery = !needle || `${stock.ticker} ${stock.company} ${stock.sector}`.toLowerCase().includes(needle);
      return matchesSector && matchesQuery;
    });
  }, [query, sector, stocks]);

  const connectionLabel = connection === "live" ? "Live" : connection === "offline" ? "Offline" : "Fallback";

  return (
    <aside className="flex h-full min-h-0 flex-col bg-background" aria-label="Stock watchlist" data-testid="watchlist">
      <div className="space-y-3 border-b border-border p-3">
        <div className="flex items-center justify-between px-1 pt-1">
          <div><h2 className="text-sm font-semibold">Watchlist</h2><p className="mt-0.5 text-xs text-muted-foreground">{stocks.length} NSE instruments</p></div>
          <span className="flex items-center gap-1.5 text-[11px] text-muted-foreground"><span className={cn("size-1.5 rounded-full", connection === "live" ? "bg-emerald-400" : connection === "offline" ? "bg-red-400" : "bg-amber-400")} />{connectionLabel}</span>
        </div>
        <div className="relative"><Search className="pointer-events-none absolute left-2.5 top-2.5 size-4 text-muted-foreground" /><Input aria-label="Filter stocks" value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Filter stocks" className="pl-8" /></div>
        <Select value={sector} onValueChange={setSector}>
          <SelectTrigger aria-label="Filter by sector" className="text-xs"><SelectValue placeholder="All sectors" /></SelectTrigger>
          <SelectContent><SelectItem value="all">All sectors</SelectItem>{sectors.map((item) => <SelectItem key={item} value={item}>{item}</SelectItem>)}</SelectContent>
        </Select>
      </div>
      <ScrollArea className="min-h-0 flex-1">
        <div className="p-1.5">
          {filtered.map((stock) => {
            const quote = quotes[stock.ticker];
            const positive = (quote?.change ?? 0) >= 0;
            const active = selected === stock.ticker;
            return (
              <button
                type="button"
                key={stock.ticker}
                data-stock-ticker={stock.ticker}
                onClick={() => { onSelect(stock.ticker); onNavigate?.(); }}
                aria-pressed={active}
                className={cn("group mb-0.5 flex w-full items-center justify-between gap-2 rounded-md border border-transparent px-2.5 py-2 text-left outline-none transition-colors hover:bg-accent focus-visible:ring-2 focus-visible:ring-ring", active && "border-l-muted-foreground/60 bg-accent/70")}
              >
                <div className="min-w-0">
                  <div className="flex items-center gap-1.5"><span className={cn("font-mono text-xs font-semibold", active ? "text-primary" : "text-foreground")}>{shortTicker(stock.ticker)}</span>{stock.baseline_outperformed_models && <Tooltip><TooltipTrigger asChild><TriangleAlert aria-label="Persistence baseline caution" className="size-3 text-amber-400" /></TooltipTrigger><TooltipContent>Persistence outperformed ML in development.</TooltipContent></Tooltip>}</div>
                  <p className="mt-0.5 truncate text-[11px] text-muted-foreground">{stock.company}</p>
                </div>
                <div className="shrink-0 text-right">{quote ? <><p className="font-mono text-[11px] text-foreground">{inr(quote.currentPrice)}</p><p className={cn("mt-0.5 font-mono text-[10px]", positive ? "text-emerald-400" : "text-red-400")}>{signed(quote.percentChange, "%")}</p></> : <span className="text-xs text-muted-foreground">—</span>}</div>
              </button>
            );
          })}
          {!filtered.length && <div className="px-4 py-10 text-center"><p className="text-sm">No matching stocks</p><p className="mt-1 text-xs text-muted-foreground">Adjust the symbol or sector filter.</p></div>}
        </div>
      </ScrollArea>
      <Separator />
      <p className="p-3 text-[10px] leading-4 text-muted-foreground">Quotes are best-effort Yahoo data. <TriangleAlert className="inline size-3 text-amber-400" /> marks a persistence-baseline caution.</p>
    </aside>
  );
}
