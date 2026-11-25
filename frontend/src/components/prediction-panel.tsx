"use client";

import { ArrowDownRight, ArrowUpRight, Info, TriangleAlert } from "lucide-react";
import { Accordion, AccordionContent, AccordionItem, AccordionTrigger } from "@/components/ui/accordion";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Card } from "@/components/ui/card";
import { Separator } from "@/components/ui/separator";
import { Skeleton } from "@/components/ui/skeleton";
import { ErrorState } from "@/components/research/error-state";
import { formatDate, inr, signed } from "@/lib/format";
import { cn } from "@/lib/utils";
import type { Prediction } from "@/types/types";

function Metric({ label, value, note }: { label: string; value: string; note?: string }) {
  return <div className="rounded-md border border-border/70 bg-muted/30 p-3"><p className="text-[10px] font-medium uppercase tracking-wide text-muted-foreground">{label}</p><p className="mt-1.5 font-mono text-sm font-semibold">{value}</p>{note && <p className="mt-1 text-[10px] text-muted-foreground">{note}</p>}</div>;
}

export function PredictionPanel({ prediction, loading, error, onRetry }: { prediction: Prediction | null; loading: boolean; error: string | null; onRetry: () => void }) {
  if (loading && !prediction) return <Card className="p-4"><Skeleton className="h-4 w-40" /><Skeleton className="mt-6 h-9 w-48" /><Skeleton className="mt-3 h-3 w-40" /><Skeleton className="mt-6 h-28 w-full" /><div className="mt-4 grid grid-cols-2 gap-3"><Skeleton className="h-20" /><Skeleton className="h-20" /></div></Card>;
  if (error && !prediction) return <Card className="p-4"><ErrorState title="Forecast unavailable" message={error} onRetry={onRetry} /></Card>;
  if (!prediction) return null;

  const { prediction_interval: interval, evaluation } = prediction;
  const range = Math.max(interval.upper - interval.lower, Number.EPSILON);
  const pointPosition = Math.min(100, Math.max(0, (prediction.predicted_close - interval.lower) / range * 100));
  const closePosition = Math.min(100, Math.max(0, (prediction.latest_completed_close - interval.lower) / range * 100));
  const positive = prediction.predicted_change >= 0;
  const testAdvantage = evaluation.persistence_test_rmse - evaluation.test_rmse;
  const statusVariant = prediction.stale ? "warning" : prediction.data_status === "cached" ? "secondary" : "success";

  return (
    <Card className="overflow-hidden" data-testid="forecast-panel">
      <div className="flex items-start justify-between gap-3 border-b border-border p-4">
        <div><h2 className="text-sm font-semibold">Next-session research forecast</h2><p className="mt-1 text-xs text-muted-foreground">{prediction.model.label}</p></div>
        <Badge variant={statusVariant} className="capitalize">{prediction.data_status}</Badge>
      </div>
      <div className="space-y-4 p-4">
        <div>
          <div className="flex flex-wrap items-end gap-x-3 gap-y-1"><p className="font-mono text-3xl font-semibold tracking-tight">{inr(prediction.predicted_close)}</p><p className={cn("flex items-center pb-1 font-mono text-xs font-medium", positive ? "text-emerald-400" : "text-red-400")}>{positive ? <ArrowUpRight className="size-3.5" /> : <ArrowDownRight className="size-3.5" />}{signed(prediction.predicted_change)} · {signed(prediction.predicted_percent_change, "%")}</p></div>
          <p className="mt-2 text-xs text-muted-foreground">Target {formatDate(prediction.expected_target_session)} · Base {inr(prediction.latest_completed_close)}</p>
        </div>

        <div className="rounded-md border border-border/70 bg-muted/30 p-3">
          <div className="flex items-center justify-between gap-2"><span className="text-xs font-medium">Empirical range</span><Badge variant="outline">90% nominal</Badge></div>
          <div className="mt-3 flex items-center justify-between gap-3 font-mono text-[11px] text-muted-foreground"><span>{inr(interval.lower)}</span><span>{inr(interval.upper)}</span></div>
          <div className="relative mt-4 h-1.5 rounded-full bg-secondary">
            <div className="absolute top-1/2 h-4 w-px -translate-y-1/2 bg-muted-foreground" style={{ left: `${closePosition}%` }} title="Latest completed close" />
            <div className="absolute top-1/2 size-3 -translate-x-1/2 -translate-y-1/2 rounded-full border-2 border-card bg-primary" style={{ left: `${pointPosition}%` }} title="Point forecast" />
          </div>
          <div className="mt-3 flex items-center justify-between gap-2 text-[10px] text-muted-foreground"><span>{(interval.test_coverage * 100).toFixed(1)}% test coverage</span><span>Heuristic, not guaranteed</span></div>
        </div>

        <Alert variant={testAdvantage > 0 ? "default" : "warning"}>
          <div className="flex items-start gap-2"><TriangleAlert className={cn("mt-0.5 size-4 shrink-0", testAdvantage > 0 ? "text-muted-foreground" : "text-amber-400")} /><div><AlertTitle>{testAdvantage > 0 ? "Champion lower test RMSE" : "Persistence lower test RMSE"}</AlertTitle><AlertDescription>{testAdvantage > 0 ? `RMSE is ${inr(testAdvantage)} below persistence in this window. This isolated result does not establish a trading edge.` : `Persistence: ${inr(evaluation.persistence_test_rmse)}. Champion: ${inr(evaluation.test_rmse)}. No robust incremental advantage is demonstrated.`}</AlertDescription></div></div>
        </Alert>

        <div className="grid grid-cols-2 gap-2.5">
          <Metric label="OOF RMSE" value={inr(evaluation.cv_rmse)} note="Development folds" />
          <Metric label="Test RMSE" value={inr(evaluation.test_rmse)} note={`MAE ${inr(evaluation.test_mae)}`} />
          <Metric label="Test MAPE" value={`${evaluation.test_mape_percent.toFixed(2)}%`} note="Absolute price error" />
          <Metric label="Direction" value={`${evaluation.test_directional_accuracy_percent.toFixed(1)}%`} note={`Price-level R² ${evaluation.test_r2.toFixed(3)}`} />
        </div>

        {prediction.warnings.length > 0 && <div className="space-y-2">{prediction.warnings.map((warning) => <p key={warning} className="flex gap-2 text-[11px] leading-4 text-amber-200/70"><TriangleAlert className="mt-0.5 size-3 shrink-0" />{warning}</p>)}</div>}
        <Separator />
        <Accordion type="single" collapsible>
          <AccordionItem value="provenance" className="border-0"><AccordionTrigger>Model and data provenance</AccordionTrigger><AccordionContent><dl className="space-y-2 text-xs"><div className="flex justify-between gap-4"><dt className="text-muted-foreground">Training rows</dt><dd className="font-mono">{prediction.model.training_rows.toLocaleString("en-IN")}</dd></div><div className="flex justify-between gap-4"><dt className="text-muted-foreground">Data through</dt><dd>{formatDate(prediction.model.training_data_through)}</dd></div><div className="flex justify-between gap-4"><dt className="text-muted-foreground">Trained at</dt><dd className="text-right">{formatDate(prediction.model.trained_at, true)}</dd></div><div><dt className="text-muted-foreground">Parameters</dt><dd className="mt-1 break-all font-mono text-[11px]">{JSON.stringify(prediction.model.parameters)}</dd></div></dl></AccordionContent></AccordionItem>
        </Accordion>
        <p className="flex gap-2 text-[10px] leading-4 text-muted-foreground"><Info className="mt-0.5 size-3 shrink-0" />{prediction.disclaimer} Adjusted-price research excludes transaction costs and executable-order simulation.</p>
      </div>
    </Card>
  );
}
