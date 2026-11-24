"use client";

import { useState } from "react";
import { Check, Copy, Database, ExternalLink, GitBranch, PackageCheck, ShieldCheck, SlidersHorizontal } from "lucide-react";
import { Accordion, AccordionContent, AccordionItem, AccordionTrigger } from "@/components/ui/accordion";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { API_URL } from "@/lib/api";
import type { Health } from "@/types/types";

const steps = [
  { icon: Database, title: "Immutable market snapshot", detail: "Ten years of auto-adjusted daily OHLCV data, structural validation, CSV checksums, and a versioned manifest." },
  { icon: SlidersHorizontal, title: "Causal feature frame", detail: "Thirty-eight own-stock price, technical, candle, volume, and calendar features using completed bars only." },
  { icon: GitBranch, title: "Development-only selection", detail: "The oldest 80% supplies five expanding TimeSeriesSplit folds. Candidates compete on mean fold price RMSE." },
  { icon: ShieldCheck, title: "Untouched evaluation", detail: "The latest 20% remains outside tuning and champion selection. Persistence is evaluated on identical targets." },
  { icon: PackageCheck, title: "Checked champion serving", detail: "A separate all-row production refit is packaged, checksummed, and lazily loaded through a bounded model LRU." },
];

function CopyId({ value }: { value: string }) {
  const [copied, setCopied] = useState(false);
  const copy = async () => {
    await navigator.clipboard.writeText(value);
    setCopied(true);
    window.setTimeout(() => setCopied(false), 1500);
  };
  return <Button variant="ghost" size="icon" className="size-7" onClick={copy} aria-label={copied ? "Copied" : `Copy ${value}`}>{copied ? <Check className="text-primary" /> : <Copy />}</Button>;
}

export function MethodologyPanel({ health, baselineCautions }: { health: Health | null; baselineCautions: number }) {
  return (
    <div className="grid items-start gap-4 xl:grid-cols-[minmax(0,1.4fr)_minmax(300px,0.6fr)]">
      <Card>
        <CardHeader className="border-b border-border"><CardTitle>Research methodology</CardTitle><CardDescription>One traceable pipeline from provider history to a forecast response. Test metrics are not used for selection.</CardDescription></CardHeader>
        <div className="p-5">
          <ol className="relative space-y-0">
            {steps.map(({ icon: Icon, title, detail }, index) => <li key={title} className="relative flex gap-4 pb-6 last:pb-0">
              {index < steps.length - 1 && <span className="absolute left-[15px] top-8 h-[calc(100%-8px)] w-px bg-border" aria-hidden="true" />}
              <span className="relative z-10 grid size-8 shrink-0 place-items-center rounded-md border border-border bg-card"><Icon className="size-3.5 text-primary" /></span>
              <div><div className="flex items-center gap-2"><span className="font-mono text-[10px] text-muted-foreground">0{index + 1}</span><h3 className="text-sm font-medium">{title}</h3></div><p className="mt-1.5 max-w-2xl text-xs leading-5 text-muted-foreground">{detail}</p></div>
            </li>)}
          </ol>
        </div>
      </Card>
      <div className="space-y-4">
        <Card>
          <CardHeader className="border-b border-border"><div className="flex items-center justify-between gap-3"><div><CardTitle>Active registry</CardTitle><CardDescription className="mt-1">Runtime provenance and capacity</CardDescription></div><Badge variant={health ? "success" : "secondary"}>{health ? "Healthy" : "Loading"}</Badge></div></CardHeader>
          <div className="space-y-3 p-4 text-xs">
            <div><p className="text-muted-foreground">Experiment</p><div className="mt-1 flex items-center justify-between gap-2"><code className="truncate font-mono text-[11px]">{health?.experiment_id ?? "—"}</code>{health && <CopyId value={health.experiment_id} />}</div></div>
            <div><p className="text-muted-foreground">Snapshot</p><div className="mt-1 flex items-center justify-between gap-2"><code className="truncate font-mono text-[11px]">{health?.snapshot_id ?? "—"}</code>{health && <CopyId value={health.snapshot_id} />}</div></div>
            <div className="grid grid-cols-3 gap-2 pt-2">{[{ label: "Champions", value: health?.models_available ?? 15 }, { label: "Loaded", value: health?.models_loaded ?? 0 }, { label: "Baseline cautions", value: baselineCautions }].map((item) => <div key={item.label} className="rounded-md border border-border/70 bg-muted/30 p-2.5"><p className="font-mono text-lg font-semibold">{item.value}</p><p className="mt-1 text-[10px] leading-3 text-muted-foreground">{item.label}</p></div>)}</div>
            <Button variant="outline" size="sm" asChild><a href={`${API_URL}/docs`} target="_blank" rel="noreferrer">Inspect API schema<ExternalLink /></a></Button>
          </div>
        </Card>
        <Card>
          <CardHeader className="border-b border-border"><CardTitle>Interpretation boundaries</CardTitle><CardDescription>What this terminal does—and does not—establish.</CardDescription></CardHeader>
          <div className="px-4"><Accordion type="single" collapsible defaultValue="forecast">
            <AccordionItem value="forecast"><AccordionTrigger>Forecast semantics</AccordionTrigger><AccordionContent><p className="text-xs leading-5 text-muted-foreground">The estimator predicts next-session log return and converts it to adjusted close in INR. The latest completed close is the base; the expected target is the next observed NSE session.</p></AccordionContent></AccordionItem>
            <AccordionItem value="interval"><AccordionTrigger>Empirical interval</AccordionTrigger><AccordionContent><p className="text-xs leading-5 text-muted-foreground">The 5th and 95th development OOF log-residual quantiles form a heuristic range. It is not a conformal interval or a guarantee of future coverage.</p></AccordionContent></AccordionItem>
            <AccordionItem value="baseline"><AccordionTrigger>Persistence benchmark</AccordionTrigger><AccordionContent><p className="text-xs leading-5 text-muted-foreground">Persistence carries the latest close forward. Low price-level error or high R² is not enough: a useful model must improve on this simple baseline and demonstrate directional value.</p></AccordionContent></AccordionItem>
            <AccordionItem value="risk"><AccordionTrigger>Research, not financial advice</AccordionTrigger><AccordionContent><p className="text-xs leading-5 text-muted-foreground">No transaction costs, slippage, order execution, portfolio construction, or profitability simulation is included. Quotes are delayed best-effort provider data.</p></AccordionContent></AccordionItem>
          </Accordion></div>
        </Card>
      </div>
    </div>
  );
}
