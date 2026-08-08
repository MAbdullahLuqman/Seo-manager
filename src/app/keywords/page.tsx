import type { Metadata } from "next";
import { ArrowUpRight } from "lucide-react";
import { PageMatrix } from "@/components/page-matrix";
import { getSeoData } from "@/lib/seo-data";
import { formatNumber, isLowHanging } from "@/lib/seo-api";

export const metadata: Metadata = {
  title: "Keyword Opportunities",
  description: "Queries ranking on page two with real impression volume from Firestore data.",
};

export const dynamic = "force-dynamic";

export default async function Keywords() {
  const { rows, error } = await getSeoData();
  const opportunities = rows
    .filter(isLowHanging)
    .sort((a, b) => b.impressions - a.impressions)
    .slice(0, 6);

  return (
    <div className="space-y-6">
      <header>
        <h1 className="text-2xl font-semibold tracking-tight text-foreground">
          Keyword Opportunities
        </h1>
        <p className="text-sm text-muted-foreground">
          Positions 8-20 with at least 1,500 impressions
        </p>
      </header>

      {error && (
        <div className="rounded-2xl border border-warning/40 bg-warning-soft/20 p-4 text-sm text-warning">
          Real Firestore data is not available yet: {error}
        </div>
      )}

      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
        {opportunities.map((row) => (
          <article
            key={row.id}
            className="rounded-2xl border border-border bg-card p-5 shadow-soft transition-all duration-200 hover:-translate-y-0.5 hover:shadow-lift"
          >
            <div className="flex items-start justify-between gap-3">
              <p className="text-base font-semibold text-foreground">{row.query || row.url}</p>
              <span className="inline-flex items-center gap-1 rounded-full bg-warning-soft px-2 py-1 text-xs font-semibold text-warning">
                #{row.position.toFixed(1)}
              </span>
            </div>
            <p className="mt-1 truncate text-sm text-muted-foreground">{row.url}</p>
            <div className="mt-4 flex items-center gap-4 text-sm">
              <span className="tabular-nums text-foreground">
                {formatNumber(row.impressions)} impressions
              </span>
              <span className="inline-flex items-center gap-1 text-success">
                <ArrowUpRight className="size-4" />
                {formatNumber(Math.max(0, Math.round(row.impressions * 0.06 - row.clicks)))} clicks
                to gain
              </span>
            </div>
          </article>
        ))}
        {opportunities.length === 0 && (
          <p className="text-sm text-muted-foreground">No real page-two opportunities found yet.</p>
        )}
      </div>

      <PageMatrix
        rows={rows}
        title="Query explorer"
        description="Toggle the filter to isolate low-hanging keywords"
      />
    </div>
  );
}
