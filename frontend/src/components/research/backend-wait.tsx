"use client";

import { Clock3 } from "lucide-react";
import { Card } from "@/components/ui/card";

export type BackendWaitPhase = "connecting" | "warming";

interface BackendWaitProps {
  phase: BackendWaitPhase;
  elapsedSeconds: number;
  attempt: number;
}

function formatElapsed(totalSeconds: number): string {
  const minutes = Math.floor(totalSeconds / 60);
  const seconds = totalSeconds % 60;
  return `${String(minutes).padStart(2, "0")}:${String(seconds).padStart(2, "0")}`;
}

export function BackendWait({ phase, elapsedSeconds, attempt }: BackendWaitProps) {
  const warming = phase === "warming";
  return (
    <Card className="flex min-h-[22rem] flex-col items-center justify-center gap-7 p-8 text-center" data-testid="backend-wait">
      <div className="relative grid size-24 place-items-center" aria-hidden="true" data-testid="backend-wait-animation">
        <span className="absolute inset-0 animate-backend-pulse rounded-full border border-primary/40" />
        <span className="absolute inset-0 animate-backend-pulse rounded-full border border-primary/30 [animation-delay:800ms]" />
        <span className="absolute inset-3 animate-backend-pulse rounded-full border border-primary/50 [animation-delay:1.6s]" />
        <span className="relative grid size-12 place-items-center rounded-full border border-border bg-secondary">
          <svg className="size-6 animate-backend-spin text-primary" viewBox="0 0 24 24" fill="none">
            <circle cx="12" cy="12" r="9" stroke="currentColor" strokeOpacity="0.22" strokeWidth="2" />
            <path d="M21 12a9 9 0 0 0-9-9" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
          </svg>
        </span>
      </div>

      <div className="max-w-lg space-y-2.5" role="status" aria-live="polite">
        <h2 className="text-base font-semibold tracking-tight">
          {warming ? "Waking up the research backend" : "Connecting to the research backend"}
        </h2>
        <p className="text-sm leading-6 text-muted-foreground">
          The API runs on Render&apos;s free tier, which sleeps after 15 minutes without traffic. The first
          request restarts the container, and this usually takes under a minute. Please wait.
        </p>
        <p className="text-xs text-muted-foreground">
          {warming
            ? `Retrying automatically — attempt ${attempt}. You can leave this tab open.`
            : "Opening the first connection. You can leave this tab open."}
        </p>
      </div>

      <p className="flex items-center gap-1.5 font-mono text-xs text-muted-foreground" aria-hidden="true">
        <Clock3 className="size-3.5" />
        {formatElapsed(elapsedSeconds)} elapsed
      </p>
    </Card>
  );
}
