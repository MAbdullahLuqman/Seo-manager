import "server-only";

import type { PageRow, SummaryMetrics, TimeseriesPoint } from "@/lib/seo-types";

export interface SeoDataState {
  rows: PageRow[];
  series: TimeseriesPoint[];
  summary: SummaryMetrics;
  source: "postgres";
  error?: string;
}

const emptySummary: SummaryMetrics = {
  impressions: { value: 0, changePct: 0 },
  clicks: { value: 0, changePct: 0 },
  ctr: { value: 0, changePct: 0 },
  sessions: { value: 0, changePct: 0 },
};

export async function getSeoData(): Promise<SeoDataState> {
  return {
    rows: [],
    series: [],
    summary: emptySummary,
    source: "postgres",
    error: "No imported Google metrics found yet.",
  };
}
