"use client";

import { Award, FlaskConical, Info } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Card, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { Table, TableBody, TableCaption, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { ErrorState } from "@/components/research/error-state";
import { inr } from "@/lib/format";
import { cn } from "@/lib/utils";
import type { StockModels } from "@/types/types";

export function ModelComparison({ data, loading, error, onRetry }: { data: StockModels | null; loading: boolean; error: string | null; onRetry: () => void }) {
  if (loading && !data) return <Card className="p-5"><Skeleton className="h-5 w-56" /><Skeleton className="mt-5 h-72" /></Card>;
  if (error && !data) return <Card className="p-5"><ErrorState title="Model comparison unavailable" message={error} onRetry={onRetry} /></Card>;
  if (!data) return null;

  const champion = data.models.find((model) => model.selected_champion);
  const bestMape = Math.min(...data.models.map((model) => model.test_mape_percent));
  const maxRmse = Math.max(...data.models.map((model) => model.test_rmse));
  return (
    <Card data-testid="model-workspace">
      <CardHeader className="border-b border-border">
        <div className="flex items-center gap-2"><FlaskConical className="size-4 text-muted-foreground" /><CardTitle>Model evaluation</CardTitle></div>
        <CardDescription>{data.selection_policy}</CardDescription>
        <div className="mt-3 grid gap-3 sm:grid-cols-3">
          <div className="rounded-md border border-border/70 bg-muted/30 p-3"><p className="text-[10px] uppercase tracking-wide text-muted-foreground">Deployed champion</p><p className="mt-1.5 flex items-center gap-1.5 text-sm font-medium"><Award className="size-3.5 text-primary" />{champion?.model_label ?? "—"}</p></div>
          <div className="rounded-md border border-border/70 bg-muted/30 p-3"><p className="text-[10px] uppercase tracking-wide text-muted-foreground">Evaluated families</p><p className="mt-1.5 font-mono text-sm font-semibold">{data.models.length}</p></div>
          <div className="rounded-md border border-border/70 bg-muted/30 p-3"><p className="text-[10px] uppercase tracking-wide text-muted-foreground">Lowest test MAPE <span className="normal-case">(diagnostic)</span></p><p className="mt-1.5 font-mono text-sm font-semibold">{bestMape.toFixed(2)}%</p></div>
        </div>
      </CardHeader>
      <div className="p-4">
        <Table className="min-w-[820px]" data-testid="model-table">
          <TableHeader><TableRow className="hover:bg-transparent"><TableHead>Model</TableHead><TableHead className="text-right">OOF RMSE</TableHead><TableHead className="text-right">Test RMSE</TableHead><TableHead className="text-right">Test MAPE</TableHead><TableHead className="text-right">Direction</TableHead><TableHead className="text-right">R²</TableHead><TableHead>Relative test error</TableHead></TableRow></TableHeader>
          <TableBody>{data.models.map((model) => <TableRow key={model.family} data-model-family={model.family} className={cn("font-mono text-xs", model.selected_champion && "bg-primary/[0.045]")}>
            <TableCell className="font-sans"><div className="flex items-center gap-2 font-medium">{model.model_label}{model.selected_champion && <Badge>Champion</Badge>}</div><p className="mt-1 text-[10px] text-muted-foreground">{model.candidates_evaluated} candidates · {model.cv_observations.toLocaleString("en-IN")} OOF rows</p></TableCell>
            <TableCell className="text-right">{inr(model.cv_rmse)}</TableCell><TableCell className="text-right">{inr(model.test_rmse)}</TableCell><TableCell className="text-right">{model.test_mape_percent.toFixed(2)}%</TableCell><TableCell className="text-right">{model.test_directional_accuracy_percent.toFixed(1)}%</TableCell><TableCell className="text-right">{model.test_r2.toFixed(3)}</TableCell>
            <TableCell><div className="h-1.5 w-28 overflow-hidden rounded-full bg-secondary"><div className={cn("h-full rounded-full", model.selected_champion ? "bg-primary" : "bg-muted-foreground/40")} style={{ width: `${Math.max(3, model.test_rmse / maxRmse * 100)}%` }} /></div></TableCell>
          </TableRow>)}</TableBody>
          <TableCaption className="flex gap-2 text-left"><Info className="mt-0.5 size-3 shrink-0" />Lower RMSE and MAPE are better. Test metrics are shown for diagnosis only; they do not select the champion. High price-level R² does not establish return-prediction skill.</TableCaption>
        </Table>
      </div>
    </Card>
  );
}
