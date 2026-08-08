import type { Metadata } from "next";
import { SearchConsoleConnect } from "@/app/settings/search-console-connect";

export const metadata: Metadata = {
  title: "Settings",
  description: "Manage the connected property, data sources and backend endpoint.",
};

function Row({ label, value, hint }: { label: string; value: string; hint?: string }) {
  return (
    <div className="flex flex-wrap items-center justify-between gap-2 border-b border-border py-4 last:border-0">
      <div>
        <p className="text-sm font-medium text-foreground">{label}</p>
        {hint && <p className="text-xs text-muted-foreground">{hint}</p>}
      </div>
      <span className="rounded-lg bg-secondary px-2.5 py-1 font-mono text-xs text-foreground">
        {value}
      </span>
    </div>
  );
}

export default function SettingsPage() {
  return (
    <div className="space-y-6">
      <header>
        <h1 className="text-2xl font-semibold tracking-tight text-foreground">Settings</h1>
        <p className="text-sm text-muted-foreground">Property, data sources and API connection</p>
      </header>

      <SearchConsoleConnect />

      <section className="rounded-2xl border border-border bg-card p-5 shadow-soft">
        <h2 className="text-base font-semibold text-foreground">Data sources</h2>
        <Row
          label="Google Search Console"
          value="Pending access"
          hint="Will populate Firestore page metrics after OAuth/API access is added"
        />
        <Row
          label="Google Analytics 4"
          value="Pending access"
          hint="Will populate Firestore daily metrics after GA access is added"
        />
        <Row label="Reporting window" value="30 days" hint="Rolling daily aggregation" />
      </section>

      <section className="rounded-2xl border border-border bg-card p-5 shadow-soft">
        <h2 className="text-base font-semibold text-foreground">Firestore collections</h2>
        <Row
          label="Page metrics"
          value={process.env["SEO_PAGE_METRICS_COLLECTION"] ?? "page_metrics"}
          hint="Expected fields: url, query, impressions, clicks, position, bounce_rate"
        />
        <Row
          label="Daily metrics"
          value={process.env["SEO_DAILY_METRICS_COLLECTION"] ?? "daily_metrics"}
          hint="Expected fields: date, impressions, sessions"
        />
      </section>
    </div>
  );
}
