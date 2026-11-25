import { redirect } from "next/navigation";

export default async function LegacyStockPage({ params }: { params: Promise<{ slug: string }> }) {
  const { slug } = await params;
  const symbol = decodeURIComponent(slug).toUpperCase().replace(/\.NS$/, "");
  redirect(`/?ticker=${encodeURIComponent(`${symbol}.NS`)}`);
}
