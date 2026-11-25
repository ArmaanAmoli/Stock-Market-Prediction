"use client";

import { Badge, Card, ErrorState, Skeleton, cx } from "@/components/ui";
import { formatDate, inr, signed } from "@/lib/format";
import type { Prediction } from "@/types/types";

function Metric({ label, value, note }: { label: string; value: string; note?: string }) {
  return <div className="rounded-2xl border border-white/[0.07] bg-slate-950/40 p-3"><p className="text-[10px] font-semibold uppercase tracking-wider text-slate-500">{label}</p><p className="mt-1.5 font-mono text-lg font-semibold text-slate-100">{value}</p>{note && <p className="mt-1 text-[10px] text-slate-600">{note}</p>}</div>;
}

export function PredictionPanel({ prediction, loading, error, onRetry }: { prediction: Prediction | null; loading: boolean; error: string | null; onRetry: () => void }) {
  if (loading && !prediction) {
    return <Card className="p-6"><div className="flex justify-between"><Skeleton className="h-5 w-36" /><Skeleton className="h-6 w-24 rounded-full" /></div><Skeleton className="mt-8 h-14 w-64" /><Skeleton className="mt-3 h-5 w-44" /><div className="mt-8 grid grid-cols-2 gap-3 md:grid-cols-4">{[1, 2, 3, 4].map((item) => <Skeleton key={item} className="h-20" />)}</div><Skeleton className="mt-6 h-28" /></Card>;
  }
  if (error && !prediction) return <Card className="p-6"><ErrorState title="Forecast unavailable" message={error} onRetry={onRetry} /></Card>;
  if (!prediction) return null;

  const { prediction_interval: interval, evaluation } = prediction;
  const range = Math.max(interval.upper - interval.lower, Number.EPSILON);
  const pointPosition = Math.min(100, Math.max(0, (prediction.predicted_close - interval.lower) / range * 100));
  const closePosition = Math.min(100, Math.max(0, (prediction.latest_completed_close - interval.lower) / range * 100));
  const positive = prediction.predicted_change >= 0;
  const testAdvantage = evaluation.persistence_test_rmse - evaluation.test_rmse;

  return (
    <Card className="overflow-hidden">
      <div className="border-b border-white/10 p-6">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div><p className="text-[11px] font-bold uppercase tracking-[0.2em] text-sky-400">Next-session research forecast</p><p className="mt-2 text-sm text-slate-400">Expected target · <span className="font-medium text-slate-200">{formatDate(prediction.expected_target_session)}</span></p></div>
          <div className="flex flex-wrap gap-2"><Badge tone="sky">{prediction.model.label}</Badge><Badge tone={prediction.stale ? "amber" : prediction.data_status === "cached" ? "slate" : "emerald"}>{prediction.data_status}</Badge></div>
        </div>
        <div className="mt-7 flex flex-wrap items-end gap-x-5 gap-y-3">
          <p className="font-mono text-4xl font-semibold tracking-tight text-white sm:text-5xl">{inr(prediction.predicted_close)}</p>
          <p className={cx("pb-1 font-mono text-sm font-semibold", positive ? "text-emerald-400" : "text-rose-400")}>{positive ? "↗" : "↘"} {signed(prediction.predicted_change)} · {signed(prediction.predicted_percent_change, "%")}</p>
        </div>
        <p className="mt-3 text-xs text-slate-500">Latest completed adjusted close: <span className="font-mono text-slate-300">{inr(prediction.latest_completed_close)}</span> · {formatDate(prediction.market_data_through)}</p>

        <div className="mt-8 rounded-2xl border border-white/[0.07] bg-slate-950/40 p-4">
          <div className="flex items-center justify-between text-xs"><span className="font-mono text-slate-400">{inr(interval.lower)}</span><span className="font-semibold text-slate-300">Heuristic 90% empirical range</span><span className="font-mono text-slate-400">{inr(interval.upper)}</span></div>
          <div className="relative mt-5 h-2 rounded-full bg-gradient-to-r from-sky-900 via-sky-500/70 to-sky-900">
            <div className="absolute top-1/2 h-5 w-0.5 -translate-y-1/2 bg-slate-400" style={{ left: `${closePosition}%` }} title="Latest completed close" />
            <div className="absolute top-1/2 size-4 -translate-x-1/2 -translate-y-1/2 rounded-full border-2 border-slate-950 bg-white shadow-[0_0_20px_rgba(56,189,248,0.8)]" style={{ left: `${pointPosition}%` }} title="Point forecast" />
          </div>
          <div className="mt-3 flex justify-between text-[10px] text-slate-600"><span>Observed test coverage: {(interval.test_coverage * 100).toFixed(1)}%</span><span>Not a guaranteed confidence interval</span></div>
        </div>
      </div>

      <div className="grid grid-cols-2 gap-3 p-6 md:grid-cols-4">
        <Metric label="Development RMSE" value={inr(evaluation.cv_rmse)} note="OOF model selection" />
        <Metric label="Untouched test RMSE" value={inr(evaluation.test_rmse)} note={`Persistence ${inr(evaluation.persistence_test_rmse)}`} />
        <Metric label="Test MAPE" value={`${evaluation.test_mape_percent.toFixed(2)}%`} note="Mean absolute percentage error" />
        <Metric label="Direction accuracy" value={`${evaluation.test_directional_accuracy_percent.toFixed(1)}%`} note={`Price-level R² ${evaluation.test_r2.toFixed(3)}`} />
      </div>

      <div className="px-6 pb-6">
        <div className={cx("rounded-2xl border p-4", testAdvantage > 0 ? "border-emerald-500/20 bg-emerald-500/5" : "border-amber-500/25 bg-amber-500/5")}>
          <div className="flex gap-3"><span className={cx("mt-0.5 text-lg", testAdvantage > 0 ? "text-emerald-300" : "text-amber-300")}>{testAdvantage > 0 ? "✓" : "△"}</span><div><h3 className={cx("text-sm font-semibold", testAdvantage > 0 ? "text-emerald-200" : "text-amber-200")}>{testAdvantage > 0 ? "The champion beat persistence on this test window" : "No demonstrated advantage over persistence"}</h3><p className="mt-1 text-xs leading-5 text-slate-400">{testAdvantage > 0 ? `Test RMSE is ${inr(testAdvantage)} lower than simply carrying the latest close forward. This single window does not establish a trading edge.` : `Persistence test RMSE is ${inr(evaluation.persistence_test_rmse)} versus ${inr(evaluation.test_rmse)} for the champion. High price-level R² must not be mistaken for useful directional prediction.`}</p></div></div>
        </div>
        {prediction.warnings.map((warning) => <p key={warning} className="mt-3 text-xs leading-5 text-amber-200/70">△ {warning}</p>)}
        <details className="mt-5 rounded-xl border border-white/[0.07] bg-slate-950/30 px-4 py-3 text-xs text-slate-500">
          <summary className="cursor-pointer font-medium text-slate-400">Model and data provenance</summary>
          <dl className="mt-3 grid gap-2 sm:grid-cols-2"><div><dt>Trained at</dt><dd className="mt-1 text-slate-300">{formatDate(prediction.model.trained_at, true)}</dd></div><div><dt>Training data through</dt><dd className="mt-1 text-slate-300">{formatDate(prediction.model.training_data_through)}</dd></div><div><dt>Training rows</dt><dd className="mt-1 font-mono text-slate-300">{prediction.model.training_rows}</dd></div><div><dt>Best parameters</dt><dd className="mt-1 break-all font-mono text-slate-300">{JSON.stringify(prediction.model.parameters)}</dd></div></dl>
        </details>
        <p className="mt-4 text-[11px] leading-5 text-slate-600">{prediction.disclaimer} Forecasts use adjusted prices and do not include transaction costs, news, fundamentals, or live intraday signals.</p>
      </div>
    </Card>
  );
}
