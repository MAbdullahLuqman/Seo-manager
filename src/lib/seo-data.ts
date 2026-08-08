import "server-only";

import { getFirebaseAdminDb } from "@/lib/firebase/admin";
import type { PageRow, SummaryMetrics, TimeseriesPoint } from "@/lib/seo-types";

const DEFAULT_DAYS = 30;

export interface SeoDataState {
  rows: PageRow[];
  series: TimeseriesPoint[];
  summary: SummaryMetrics;
  source: "firestore";
  error?: string;
}

const emptySummary: SummaryMetrics = {
  impressions: { value: 0, changePct: 0 },
  clicks: { value: 0, changePct: 0 },
  ctr: { value: 0, changePct: 0 },
  sessions: { value: 0, changePct: 0 },
};

function numberFrom(value: unknown, fallback = 0): number {
  return typeof value === "number" && Number.isFinite(value) ? value : fallback;
}

function stringFrom(value: unknown, fallback = ""): string {
  return typeof value === "string" ? value : fallback;
}

function toPageRow(id: string, data: Record<string, unknown>): PageRow {
  const impressions = numberFrom(data["impressions"]);
  const clicks = numberFrom(data["clicks"]);
  const ctr = impressions > 0 ? (clicks / impressions) * 100 : 0;

  return {
    id,
    url: stringFrom(data["url"], stringFrom(data["path"], "/")),
    query: stringFrom(data["query"], stringFrom(data["primary_query"], "")),
    impressions,
    clicks,
    position: numberFrom(data["position"], numberFrom(data["avg_position"])),
    bounceRate: numberFrom(data["bounceRate"], numberFrom(data["bounce_rate"])),
    ctr,
  };
}

function toTimeseriesPoint(id: string, data: Record<string, unknown>): TimeseriesPoint {
  const date = stringFrom(data["date"], id);
  const parsed = new Date(`${date}T00:00:00.000Z`);

  return {
    date,
    label: Number.isNaN(parsed.getTime())
      ? date
      : parsed.toLocaleDateString("en-US", {
          month: "short",
          day: "numeric",
          timeZone: "UTC",
        }),
    impressions: numberFrom(data["impressions"]),
    sessions: numberFrom(data["sessions"]),
  };
}

function buildSummary(rows: PageRow[], series: TimeseriesPoint[]): SummaryMetrics {
  const seriesImpressions = series.reduce((total, point) => total + point.impressions, 0);
  const seriesSessions = series.reduce((total, point) => total + point.sessions, 0);
  const rowImpressions = rows.reduce((total, row) => total + row.impressions, 0);
  const clicks = rows.reduce((total, row) => total + row.clicks, 0);
  const impressions = seriesImpressions || rowImpressions;

  return {
    impressions: { value: impressions, changePct: 0 },
    clicks: { value: clicks, changePct: 0 },
    ctr: { value: impressions > 0 ? (clicks / impressions) * 100 : 0, changePct: 0 },
    sessions: { value: seriesSessions, changePct: 0 },
  };
}

export async function getSeoData(days = DEFAULT_DAYS): Promise<SeoDataState> {
  try {
    const db = getFirebaseAdminDb();
    const pageCollection = process.env["SEO_PAGE_METRICS_COLLECTION"] ?? "page_metrics";
    const dailyCollection = process.env["SEO_DAILY_METRICS_COLLECTION"] ?? "daily_metrics";

    const [pageSnapshot, dailySnapshot] = await Promise.all([
      db.collection(pageCollection).limit(250).get(),
      db.collection(dailyCollection).orderBy("date", "desc").limit(days).get(),
    ]);

    const rows = pageSnapshot.docs.map((doc) => toPageRow(doc.id, doc.data()));
    const series = dailySnapshot.docs
      .map((doc) => toTimeseriesPoint(doc.id, doc.data()))
      .sort((a, b) => a.date.localeCompare(b.date));

    return {
      rows,
      series,
      summary: buildSummary(rows, series),
      source: "firestore",
    };
  } catch (error) {
    const message = error instanceof Error ? error.message : "Unable to load Firestore SEO data.";

    return {
      rows: [],
      series: [],
      summary: emptySummary,
      source: "firestore",
      error: message,
    };
  }
}
