import type { NextConfig } from "next";

// `NEXT_OUTPUT=export` produces a static site for GitHub Pages. The default
// build stays a normal Next.js server build so local development and the
// existing CI are unaffected.
const isStaticExport = process.env.NEXT_OUTPUT === "export";

// GitHub Pages serves project sites under a path prefix, so every asset and
// route needs it. The same value is exposed to the browser through
// `NEXT_PUBLIC_BASE_PATH` for the few places that build URLs by hand.
const basePath = process.env.NEXT_PUBLIC_BASE_PATH ?? "";

const nextConfig: NextConfig = {
  ...(isStaticExport ? { output: "export" as const } : {}),
  ...(basePath ? { basePath } : {}),
  ...(isStaticExport ? { trailingSlash: true, images: { unoptimized: true } } : {}),
  reactCompiler: true,
};

export default nextConfig;
