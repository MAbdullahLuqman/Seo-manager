export interface MetricValue {
  value: number;
  changePct: number;
}

export interface SummaryMetrics {
  impressions: MetricValue;
  clicks: MetricValue;
  ctr: MetricValue;
  sessions: MetricValue;
}

export interface TimeseriesPoint {
  /** ISO date, YYYY-MM-DD */
  date: string;
  /** Short display label, e.g. "Aug 5" */
  label: string;
  /** Google Search Console impressions */
  impressions: number;
  /** Google Analytics sessions */
  sessions: number;
}

export interface PageRow {
  id: string;
  url: string;
  query: string;
  impressions: number;
  clicks: number;
  /** Search Console click-through rate, percent */
  ctr?: number;
  /** Average GSC position */
  position: number;
  /** GA bounce rate, percent */
  bounceRate: number;
}
