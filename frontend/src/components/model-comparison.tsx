"use client";

import { Badge, Card, ErrorState, SectionHeading, Skeleton, cx } from "@/components/ui";
import { inr } from "@/lib/format";
import type { StockModels } from "@/types/types";

export function ModelComparison({ data, loading, error, onRetry }: { data: StockModels | null; loading: boolean; error: string | null; onRetry: () => void }) {
  if (loading && !data) return <Card className="p-6"><Skeleton className="h-6 w-56" /><Skeleton className="mt-6 h-72" /></Card>;
  if (error && !data) return <Card className="p-6"><ErrorState title="Model comparison unavailable" message={error} onRetry={onRetry} /></Card>;
  if (!data) return null;
  const maxRmse = Math.max(...data.models.map((model) => model.test_rmse));

  return (
    <Card className="p-6">
      <SectionHeading eyebrow="Model laboratory" title="Six families. One development-selected champion." description={data.selection_policy} />
      <div className="mt-6 overflow-x-auto">
        <table className="w-full min-w-[840px] border-separate border-spacing-y-2 text-left text-xs">
          <thead><tr className="text-[10px] uppercase tracking-wider text-slate-500"><th className="px-3 py-2 font-medium">Model</th><th className="px-3 py-2 font-medium">OOF RMSE</th><th className="px-3 py-2 font-medium">Test RMSE</th><th className="px-3 py-2 font-medium">Test MAPE</th><th className="px-3 py-2 font-medium">Direction</th><th className="px-3 py-2 font-medium">Relative test error</th></tr></thead>
          <tbody>{data.models.map((model) => <tr key={model.family} className={cx("text-slate-300", model.selected_champion ? "bg-sky-500/[0.08]" : "bg-slate-950/30")}>
            <td className="rounded-l-xl px-3 py-3"><div className="flex items-center gap-2 font-semibold text-slate-100">{model.model_label}{model.selected_champion && <Badge tone="sky">Champion</Badge>}</div><p className="mt-1 text-[10px] text-slate-600">{model.candidates_evaluated} candidates · {model.cv_observations} OOF rows</p></td>
            <td className="px-3 py-3 font-mono">{inr(model.cv_rmse)}</td><td className="px-3 py-3 font-mono">{inr(model.test_rmse)}</td><td className="px-3 py-3 font-mono">{model.test_mape_percent.toFixed(2)}%</td><td className="px-3 py-3 font-mono">{model.test_directional_accuracy_percent.toFixed(1)}%</td>
            <td className="rounded-r-xl px-3 py-3"><div className="h-1.5 w-32 overflow-hidden rounded-full bg-slate-800"><div className={cx("h-full rounded-full", model.selected_champion ? "bg-sky-400" : "bg-slate-600")} style={{ width: `${Math.max(3, model.test_rmse / maxRmse * 100)}%` }} /></div></td>
          </tr>)}</tbody>
        </table>
      </div>
      <p className="mt-4 text-xs leading-5 text-slate-500">The untouched test column is reported for every tuned family, but it does not choose the champion. Smaller RMSE and MAPE are better. Directional accuracy compares the predicted and actual sign of the next-session change; price-level R² alone is not evidence of tradable skill.</p>
    </Card>
  );
}
