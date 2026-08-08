"use client";

import { useMemo, useState } from "react";
import { ArrowUpDown, Search, Sparkles } from "lucide-react";
import type { PageRow } from "@/lib/seo-types";
import { formatNumber, isLowHanging } from "@/lib/seo-api";

type SortKey = "impressions" | "clicks" | "position" | "bounceRate";

function positionTone(position: number) {
  if (position <= 3) return "bg-success-soft text-success";
  if (position <= 10) return "bg-accent text-accent-foreground";
  return "bg-warning-soft text-warning";
}

function bounceTone(rate: number) {
  if (rate < 40) return "text-success";
  if (rate < 60) return "text-foreground";
  return "text-warning";
}

export function PageMatrix({
  rows,
  title = "Page-level content matrix",
  description = "Every page and the query that earns it impressions",
}: {
  rows: PageRow[];
  title?: string;
  description?: string;
}) {
  const [onlyLowHanging, setOnlyLowHanging] = useState(false);
  const [search, setSearch] = useState("");
  const [sort, setSort] = useState<{ key: SortKey; dir: "asc" | "desc" }>({
    key: "impressions",
    dir: "desc",
  });

  const visible = useMemo(() => {
    const term = search.trim().toLowerCase();
    return rows
      .filter((r) => (onlyLowHanging ? isLowHanging(r) : true))
      .filter((r) =>
        term ? r.url.toLowerCase().includes(term) || r.query.toLowerCase().includes(term) : true,
      )
      .sort((a, b) => (sort.dir === "asc" ? a[sort.key] - b[sort.key] : b[sort.key] - a[sort.key]));
  }, [rows, onlyLowHanging, search, sort]);

  const toggleSort = (key: SortKey) =>
    setSort((prev) =>
      prev.key === key ? { key, dir: prev.dir === "asc" ? "desc" : "asc" } : { key, dir: "desc" },
    );

  const numericHeader = (key: SortKey, label: string) => (
    <th className="px-4 py-3 text-right">
      <button
        onClick={() => toggleSort(key)}
        className="inline-flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-muted-foreground transition-colors hover:text-foreground"
      >
        {label}
        <ArrowUpDown className="size-3" />
      </button>
    </th>
  );

  return (
    <section className="rounded-2xl border border-border bg-card shadow-soft">
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-border p-5">
        <div>
          <h2 className="text-base font-semibold text-foreground">{title}</h2>
          <p className="text-sm text-muted-foreground">{description}</p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <div className="relative">
            <Search className="pointer-events-none absolute left-3 top-1/2 size-4 -translate-y-1/2 text-muted-foreground" />
            <input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Filter pages or queries"
              className="h-9 w-56 rounded-xl border border-border bg-background pl-9 pr-3 text-sm text-foreground outline-none transition-all placeholder:text-muted-foreground focus:border-ring focus:ring-2 focus:ring-ring/30"
            />
          </div>
          <button
            onClick={() => setOnlyLowHanging((v) => !v)}
            aria-pressed={onlyLowHanging}
            className={`inline-flex h-9 items-center gap-2 rounded-xl px-3.5 text-sm font-medium transition-all duration-200 ${
              onlyLowHanging
                ? "bg-primary text-primary-foreground shadow-lift"
                : "border border-border bg-background text-foreground hover:bg-secondary"
            }`}
          >
            <Sparkles className="size-4" />
            Spot Low-Hanging Keywords
          </button>
        </div>
      </div>

      <div className="overflow-x-auto">
        <table className="w-full min-w-[860px] border-collapse text-sm">
          <thead>
            <tr className="border-b border-border text-left">
              <th className="px-4 py-3 text-xs font-semibold uppercase tracking-wide text-muted-foreground">
                Page URL
              </th>
              <th className="px-4 py-3 text-xs font-semibold uppercase tracking-wide text-muted-foreground">
                Search Query
              </th>
              {numericHeader("impressions", "Impressions")}
              {numericHeader("clicks", "Clicks")}
              {numericHeader("position", "Position")}
              {numericHeader("bounceRate", "Bounce Rate")}
            </tr>
          </thead>
          <tbody>
            {visible.map((row) => (
              <tr
                key={row.id}
                className="border-b border-border/70 transition-colors last:border-0 hover:bg-secondary/70"
              >
                <td className="max-w-[280px] truncate px-4 py-3 font-medium text-foreground">
                  {row.url}
                </td>
                <td className="px-4 py-3 text-muted-foreground">{row.query}</td>
                <td className="px-4 py-3 text-right tabular-nums text-foreground">
                  {formatNumber(row.impressions)}
                </td>
                <td className="px-4 py-3 text-right tabular-nums text-foreground">
                  {formatNumber(row.clicks)}
                </td>
                <td className="px-4 py-3 text-right">
                  <span
                    className={`inline-flex min-w-12 justify-center rounded-full px-2 py-1 text-xs font-semibold tabular-nums ${positionTone(row.position)}`}
                  >
                    {row.position.toFixed(1)}
                  </span>
                </td>
                <td
                  className={`px-4 py-3 text-right font-medium tabular-nums ${bounceTone(row.bounceRate)}`}
                >
                  {row.bounceRate.toFixed(1)}%
                </td>
              </tr>
            ))}
            {visible.length === 0 && (
              <tr>
                <td colSpan={6} className="px-4 py-10 text-center text-sm text-muted-foreground">
                  No rows match the current filters.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </section>
  );
}
