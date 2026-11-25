"use client";

import { useEffect, useState } from "react";
import { BookOpen, ExternalLink, RefreshCw, Search } from "lucide-react";
import { Button } from "@/components/ui/button";
import { CommandDialog, CommandEmpty, CommandGroup, CommandInput, CommandItem, CommandList, CommandSeparator, CommandShortcut } from "@/components/ui/command";
import { API_URL } from "@/lib/api";
import { shortTicker } from "@/lib/format";
import type { Stock } from "@/types/types";

export function CommandMenu({ stocks, onSelect, onRefresh, onShowMethodology }: { stocks: Stock[]; onSelect: (ticker: string) => void; onRefresh: () => void; onShowMethodology: () => void }) {
  const [open, setOpen] = useState(false);
  useEffect(() => {
    const onKeyDown = (event: KeyboardEvent) => {
      if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === "k") {
        event.preventDefault();
        setOpen((value) => !value);
      }
    };
    document.addEventListener("keydown", onKeyDown);
    return () => document.removeEventListener("keydown", onKeyDown);
  }, []);

  const run = (action: () => void) => { action(); setOpen(false); };
  return (
    <>
      <Button variant="outline" size="sm" onClick={() => setOpen(true)} aria-label="Search research ⌘K" className="size-9 justify-center px-0 text-muted-foreground sm:w-52 sm:justify-start sm:px-3"><Search /><span className="hidden sm:inline">Search research</span><CommandShortcut className="hidden sm:block" aria-hidden="true">⌘K</CommandShortcut></Button>
      <CommandDialog open={open} onOpenChange={setOpen} title="Search research" description="Select an NSE stock or run a dashboard command">
        <CommandInput placeholder="Search stocks and commands…" />
        <CommandList>
          <CommandEmpty>No results found.</CommandEmpty>
          <CommandGroup heading="Stocks">
            {stocks.map((stock) => <CommandItem key={stock.ticker} value={`${stock.ticker} ${stock.company} ${stock.sector}`} onSelect={() => run(() => onSelect(stock.ticker))}><span className="font-mono text-xs font-semibold text-foreground">{shortTicker(stock.ticker)}</span><span className="truncate text-xs text-muted-foreground">{stock.company}</span></CommandItem>)}
          </CommandGroup>
          <CommandSeparator />
          <CommandGroup heading="Workspace">
            <CommandItem onSelect={() => run(onRefresh)}><RefreshCw />Refresh current research</CommandItem>
            <CommandItem onSelect={() => run(onShowMethodology)}><BookOpen />Open methodology</CommandItem>
            <CommandItem onSelect={() => run(() => window.open(`${API_URL}/docs`, "_blank", "noopener,noreferrer"))}><ExternalLink />Open API documentation</CommandItem>
          </CommandGroup>
        </CommandList>
      </CommandDialog>
    </>
  );
}
