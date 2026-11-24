import { CalendarDays, Gauge, Scale, ShieldAlert } from "lucide-react";
import { Card } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { formatDate, inr } from "@/lib/format";
import { cn } from "@/lib/utils";
import type { Prediction } from "@/types/types";

export function ForecastKpis({ prediction, loading }: { prediction: Prediction | null; loading: boolean }) {
  if (loading && !prediction) {
    return <div className="grid grid-cols-2 gap-3 md:grid-cols-4">{[1, 2, 3, 4].map((item) => <Card key={item} className="p-4"><Skeleton className="h-3 w-20" /><Skeleton className="mt-3 h-5 w-28" /><Skeleton className="mt-2 h-3 w-24" /></Card>)}</div>;
  }
  if (!prediction) return null;
  const { evaluation, prediction_interval: interval } = prediction;
  const persistenceDelta = (evaluation.test_rmse / evaluation.persistence_test_rmse - 1) * 100;
  const cells = [
    { icon: CalendarDays, label: "Expected target", value: formatDate(prediction.expected_target_session), note: `Data through ${formatDate(prediction.market_data_through)}` },
    { icon: ShieldAlert, label: "Empirical interval", value: `${inr(interval.lower)} – ${inr(interval.upper)}`, note: `${(interval.test_coverage * 100).toFixed(1)}% observed test coverage` },
    { icon: Gauge, label: "Test MAPE", value: `${evaluation.test_mape_percent.toFixed(2)}%`, note: `Test RMSE ${inr(evaluation.test_rmse)}` },
    { icon: Scale, label: "Champion vs persistence", value: `${persistenceDelta >= 0 ? "+" : ""}${persistenceDelta.toFixed(2)}% RMSE`, note: persistenceDelta >= 0 ? "Persistence lower on test" : "Champion lower on this test window", caution: persistenceDelta >= 0 },
  ];
  return (
    <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 xl:grid-cols-4">
      {cells.map(({ icon: Icon, label, value, note, caution }) => <Card key={label} className="p-4"><div className="flex items-center gap-2 text-[11px] font-medium text-muted-foreground"><Icon className="size-3.5" />{label}</div><p className={cn("mt-2 truncate font-mono text-sm font-semibold", caution ? "text-amber-400" : "text-foreground")} title={value}>{value}</p><p className="mt-1 truncate text-[11px] text-muted-foreground" title={note}>{note}</p></Card>)}
    </div>
  );
}
