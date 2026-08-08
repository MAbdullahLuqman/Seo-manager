import type { PageRow } from "./seo-types";

/** A "low-hanging" keyword: page 2 territory with real impression volume. */
export function isLowHanging(row: PageRow) {
  return row.position >= 8 && row.position <= 20 && row.impressions >= 1500;
}

export const formatNumber = (n: number) =>
  n >= 1000 ? new Intl.NumberFormat("en-US").format(Math.round(n)) : String(Math.round(n));
