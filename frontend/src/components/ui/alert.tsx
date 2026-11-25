import * as React from "react";
import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "@/lib/utils";

const alertVariants = cva("relative rounded-lg border px-4 py-3 text-sm", {
  variants: {
    variant: {
      default: "border-border bg-muted/40 text-foreground",
      warning: "border-amber-500/20 bg-amber-500/[0.06] text-amber-100",
      destructive: "border-red-500/20 bg-red-500/[0.06] text-red-100",
      success: "border-emerald-500/20 bg-emerald-500/[0.06] text-emerald-100",
    },
  },
  defaultVariants: { variant: "default" },
});

function Alert({ className, variant, ...props }: React.ComponentProps<"div"> & VariantProps<typeof alertVariants>) {
  return <div role="alert" className={cn(alertVariants({ variant }), className)} {...props} />;
}
function AlertTitle({ className, ...props }: React.ComponentProps<"div">) {
  return <div className={cn("mb-1 text-sm font-medium leading-5", className)} {...props} />;
}
function AlertDescription({ className, ...props }: React.ComponentProps<"div">) {
  return <div className={cn("text-xs leading-5 text-muted-foreground", className)} {...props} />;
}

export { Alert, AlertTitle, AlertDescription };
