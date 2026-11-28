"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";

/**
 * Sends a legacy `/TICKER` link to the dashboard with the ticker selected.
 *
 * A server-side `redirect()` cannot be used here: it does not survive a
 * static export, where Next.js renders an error shell instead of redirecting,
 * and it does not apply the base path that GitHub Pages serves the site
 * under. The router applies the base path itself.
 */
export function LegacyRedirect({ slug }: { slug: string }) {
  const router = useRouter();

  useEffect(() => {
    const symbol = decodeURIComponent(slug).toUpperCase().replace(/\.NS$/, "");
    router.replace(`/?ticker=${encodeURIComponent(`${symbol}.NS`)}`);
  }, [router, slug]);

  return (
    <main className="grid min-h-screen place-items-center bg-background px-6 text-foreground">
      <p className="text-sm text-muted-foreground">Redirecting to the research dashboard…</p>
    </main>
  );
}
