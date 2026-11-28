import { LegacyRedirect } from "@/components/research/legacy-redirect";
import { TICKERS } from "@/lib/tickers";

export const dynamicParams = false;

export function generateStaticParams() {
  return TICKERS.map((ticker) => ({ slug: ticker }));
}

export default async function LegacyStockPage({ params }: { params: Promise<{ slug: string }> }) {
  const { slug } = await params;
  return <LegacyRedirect slug={slug} />;
}
