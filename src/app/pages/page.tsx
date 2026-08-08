import type { Metadata } from "next";
import { PageMatrix } from "@/components/page-matrix";
import { getSeoData } from "@/lib/seo-data";
import { formatNumber } from "@/lib/seo-api";

export const metadata: Metadata = {
  title: "Page-Level Health",
  description: "Inspect indexed pages from Firestore-backed Search Console and Analytics data.",
};

export const dynamic = "force-dynamic";

export default async function PagesHealth() {
  const { rows, error } = await getSeoData();
  const healthy = rows.filter((row) => row.bounceRate > 0 && row.bounceRate < 45).length;
  const topThree = rows.filter((row) => row.position > 0 && row.position <= 3).length;

  return (
    <div className="space-y-6">
      <header>
        <h1 className="text-2xl font-semibold tracking-tight text-foreground">Page-Level Health</h1>
        <p className="text-sm text-muted-foreground">
          {rows.length} tracked pages · {topThree} in the top 3 · {healthy} with healthy engagement
        </p>
      </header>

      {error && (
        <div className="rounded-2xl border border-warning/40 bg-warning-soft/20 p-4 text-sm text-warning">
          Real Firestore data is not available yet: {error}
        </div>
      )}

      <div className="grid gap-4 sm:grid-cols-3">
        {[
          { label: "Tracked pages", value: formatNumber(rows.length) },
          { label: "Top 3 positions", value: formatNumber(topThree) },
          { label: "Bounce rate under 45%", value: formatNumber(healthy) },
        ].map((stat) => (
          <div
            key={stat.label}
            className="rounded-2xl border border-border bg-card p-5 shadow-soft"
          >
            <p className="text-3xl font-semibold tabular-nums text-foreground">{stat.value}</p>
            <p className="mt-1 text-sm text-muted-foreground">{stat.label}</p>
          </div>
        ))}
      </div>

      <PageMatrix
        rows={rows}
        title="All tracked pages"
        description="Sort any column to find pages that need attention"
      />
    </div>
  );
}
