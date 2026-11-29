"use client";

import { useState } from "react";
import { Activity, BookOpen, ExternalLink, LineChart, Menu, RefreshCw } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogDescription, DialogTitle } from "@/components/ui/dialog";
import { Separator } from "@/components/ui/separator";
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip";
import { API_URL } from "@/lib/api";
import { cn } from "@/lib/utils";
import { CommandMenu } from "@/components/research/command-menu";
import { Watchlist } from "@/components/watchlist";
import type { BackendConnectionStatus } from "@/hooks/useBackendConnection";
import type { Health, Quote, QuoteConnection, Stock } from "@/types/types";

interface Props {
  stocks: Stock[];
  health: Health | null;
  quotes: Record<string, Quote>;
  connection: QuoteConnection;
  selected: string | null;
  backendStatus: BackendConnectionStatus;
  backendBlocked: boolean;
  onSelect: (ticker: string) => void;
  onRefresh: () => void;
  onShowOverview: () => void;
  onShowMethodology: () => void;
}

const BACKEND_STATUS: Record<BackendConnectionStatus, { label: string; dot: string; pulse: boolean }> = {
  online: { label: "Registry online", dot: "bg-emerald-400", pulse: false },
  connecting: { label: "Connecting", dot: "bg-amber-400", pulse: true },
  warming: { label: "Waking up", dot: "bg-amber-400", pulse: true },
  offline: { label: "Offline", dot: "bg-red-400", pulse: false },
};

export function AppHeader({ stocks, health, quotes, connection, selected, backendStatus, backendBlocked, onSelect, onRefresh, onShowOverview, onShowMethodology }: Props) {
  const [browserOpen, setBrowserOpen] = useState(false);
  const backend = backendBlocked ? { label: "Blocked", dot: "bg-red-400", pulse: false } : BACKEND_STATUS[backendStatus];
  const backendHint =
    backendBlocked
      ? "A browser extension is blocking the research API"
      : backendStatus === "online" && health
        ? `${health.models_available} champions · ${health.models_loaded} loaded · ${health.experiment_id}`
        : backendStatus === "offline"
          ? "The research API is unreachable"
          : "Waiting for the research API to respond";
  return (
    <header className="sticky top-0 z-40 h-14 border-b border-border bg-background/95 backdrop-blur-sm">
      <div className="flex h-full items-center gap-3 px-3 sm:px-5">
        <Dialog open={browserOpen} onOpenChange={setBrowserOpen}>
          <Button variant="ghost" size="icon" className="lg:hidden" onClick={() => setBrowserOpen(true)} aria-label="Browse stocks"><Menu /></Button>
          <DialogContent className="flex h-[85vh] max-w-sm flex-col overflow-hidden p-0">
            <DialogTitle className="sr-only">Browse stocks</DialogTitle><DialogDescription className="sr-only">Search and select an NSE stock</DialogDescription>
            <Watchlist stocks={stocks} quotes={quotes} selected={selected} connection={connection} onSelect={onSelect} onNavigate={() => setBrowserOpen(false)} />
          </DialogContent>
        </Dialog>
        <button type="button" onClick={onShowOverview} className="flex shrink-0 items-center gap-2.5 rounded-md text-left outline-none focus-visible:ring-2 focus-visible:ring-ring">
          <span className="grid size-8 place-items-center rounded-md border border-border bg-card"><LineChart className="size-4 text-primary" /></span>
          <span><span className="block text-sm font-semibold tracking-tight">MarketLens</span><span className="hidden text-[10px] uppercase tracking-wider text-muted-foreground sm:block">NSE research terminal</span></span>
        </button>
        <Separator orientation="vertical" className="mx-1 hidden h-5 md:block" />
        <nav className="hidden items-center gap-1 md:flex" aria-label="Workspace">
          <Button variant="ghost" size="sm" onClick={onShowOverview}>Research</Button>
          <Button variant="ghost" size="sm" onClick={onShowMethodology}><BookOpen />Methodology</Button>
        </nav>
        <div className="ml-auto flex items-center gap-2">
          <Tooltip><TooltipTrigger asChild><div className="hidden items-center gap-1.5 text-[11px] text-muted-foreground xl:flex"><Activity className="size-3.5" /><span className={cn("size-1.5 rounded-full", backend.dot, backend.pulse && "animate-pulse")} />{backend.label}</div></TooltipTrigger><TooltipContent>{backendHint}</TooltipContent></Tooltip>
          <CommandMenu stocks={stocks} onSelect={onSelect} onRefresh={onRefresh} onShowMethodology={onShowMethodology} />
          <Button variant="ghost" size="icon" onClick={onRefresh} aria-label="Refresh research"><RefreshCw /></Button>
          <Button variant="ghost" size="icon" className="hidden sm:inline-flex" asChild><a href={`${API_URL}/docs`} target="_blank" rel="noreferrer" aria-label="Open API documentation"><ExternalLink /></a></Button>
        </div>
      </div>
    </header>
  );
}
