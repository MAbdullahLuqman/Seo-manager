import { Eye, MousePointerClick, Percent, Users } from "lucide-react";
import { PageMatrix } from "@/components/page-matrix";
import { StatCard } from "@/components/stat-card";
import { TrafficChart } from "@/components/traffic-chart";
import { getSeoData } from "@/lib/seo-data";
import { formatNumber } from "@/lib/seo-api";

export const dynamic = "force-dynamic";

function DataNotice({ error }: { error: string | undefined }) {
  if (!error) return null;

  return (
    <div className="rounded-2xl border border-warning/40 bg-warning-soft/20 p-4 text-sm text-warning">
      Real Firestore data is not available yet: {error}
    </div>
  );
}

export default async function Overview() {
  const { summary, series, rows, error } = await getSeoData();

  return (
    <div className="space-y-6">
      <header>
        <h1 className="text-2xl font-semibold tracking-tight text-foreground">Site Overview</h1>
        <p className="text-sm text-muted-foreground">
          Firestore data source · last 30 days · Search Console + Analytics
        </p>
      </header>

      <DataNotice error={error} />

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard
          label="Total Impressions"
          value={formatNumber(summary.impressions.value)}
          changePct={summary.impressions.changePct}
          icon={Eye}
        />
        <StatCard
          label="Total Clicks"
          value={formatNumber(summary.clicks.value)}
          changePct={summary.clicks.changePct}
          icon={MousePointerClick}
        />
        <StatCard
          label="Average CTR"
          value={`${summary.ctr.value.toFixed(2)}%`}
          changePct={summary.ctr.changePct}
          icon={Percent}
        />
        <StatCard
          label="Total Sessions"
          value={formatNumber(summary.sessions.value)}
          changePct={summary.sessions.changePct}
          icon={Users}
        />
      </div>

      <TrafficChart data={series} />
      <PageMatrix rows={rows} />
    </div>
  );
}
