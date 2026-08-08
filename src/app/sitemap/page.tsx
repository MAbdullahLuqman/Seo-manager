import type { Metadata } from "next";
import { SitemapClient } from "@/app/sitemap/sitemap-client";
import { getSeoData } from "@/lib/seo-data";

export const metadata: Metadata = {
  title: "Visual Sitemap",
  description: "Interactive tree of your site structure with per-page search metrics.",
};

export const dynamic = "force-dynamic";

export default async function SitemapPage() {
  const { rows, error } = await getSeoData();

  return (
    <div className="space-y-6">
      <header>
        <h1 className="text-2xl font-semibold tracking-tight text-foreground">Visual Sitemap</h1>
        <p className="text-sm text-muted-foreground">
          Structure derived from real tracked Search Console URLs
        </p>
      </header>

      {error && (
        <div className="rounded-2xl border border-warning/40 bg-warning-soft/20 p-4 text-sm text-warning">
          Real Firestore data is not available yet: {error}
        </div>
      )}

      <SitemapClient rows={rows} />
    </div>
  );
}
