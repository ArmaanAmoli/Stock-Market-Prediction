import { AlertCircle, RotateCcw } from "lucide-react";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";

export function ErrorState({ title, message, onRetry }: { title: string; message: string; onRetry?: () => void }) {
  return (
    <Alert variant="destructive" className="flex min-h-36 flex-col items-start justify-center gap-3">
      <div className="flex items-start gap-3">
        <AlertCircle className="mt-0.5 size-4 shrink-0 text-red-400" />
        <div><AlertTitle>{title}</AlertTitle><AlertDescription>{message}</AlertDescription></div>
      </div>
      {onRetry && <Button variant="outline" size="sm" onClick={onRetry}><RotateCcw />Try again</Button>}
    </Alert>
  );
}
