"use client";

import { Clock3, ShieldAlert } from "lucide-react";
import { Card } from "@/components/ui/card";
import { API_URL } from "@/lib/api";

export type BackendWaitPhase = "connecting" | "warming";

interface BackendWaitProps {
  phase: BackendWaitPhase;
  elapsedSeconds: number;
  attempt: number;
  /** True when the request produced no response, which usually means an extension is blocking it. */
  blocked: boolean;
}

function formatElapsed(totalSeconds: number): string {
  const minutes = Math.floor(totalSeconds / 60);
  const seconds = totalSeconds % 60;
  return `${String(minutes).padStart(2, "0")}:${String(seconds).padStart(2, "0")}`;
}

/** Host only, so the message stays readable whatever path the API is mounted at. */
const API_HOST = API_URL.replace(/^https?:\/\//, "").replace(/\/$/, "");

export function BackendWait({ phase, elapsedSeconds, attempt, blocked }: BackendWaitProps) {
  const warming = phase === "warming";

  if (blocked) {
    return (
      <Card className="flex min-h-[22rem] flex-col items-center justify-center gap-7 p-8 text-center" data-testid="backend-wait">
        <div className="grid size-12 place-items-center rounded-full border border-amber-500/40 bg-amber-500/10 text-amber-400" aria-hidden="true">
          <ShieldAlert className="size-5" />
        </div>

        <div className="max-w-lg space-y-2.5" role="status" aria-live="polite">
          <h2 className="text-base font-semibold tracking-tight">A browser extension is blocking the API</h2>
          <p className="text-sm leading-6 text-muted-foreground">
            Requests to <span className="font-mono text-xs">{API_HOST}</span> never reached the server. Ad blockers and privacy
            extensions commonly block Render&apos;s free-tier domains, so the dashboard cannot load any data.
          </p>
          <p className="text-sm leading-6 text-muted-foreground">
            Turn off your ad blocker or privacy extension for this site — or add{" "}
            <span className="font-mono text-xs">{API_HOST}</span> to its allowlist — then reload the page.
          </p>
        </div>

        <p className="flex items-center gap-1.5 font-mono text-xs text-muted-foreground" aria-hidden="true">
          <Clock3 className="size-3.5" />
          {formatElapsed(elapsedSeconds)} elapsed
        </p>
      </Card>
    );
  }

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
          The API runs on Render&apos;s free tier, which sleeps after 15 minutes without traffic. The first request restarts the
          container, and this usually takes under a minute. Please wait.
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