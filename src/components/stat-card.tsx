import { TrendingUp } from "lucide-react";
import type { LucideIcon } from "lucide-react";

export function StatCard({
  label,
  value,
  changePct,
  icon: Icon,
}: {
  label: string;
  value: string;
  changePct: number;
  icon: LucideIcon;
}) {
  return (
    <div className="group rounded-2xl border border-border bg-card p-5 shadow-soft transition-all duration-200 hover:-translate-y-0.5 hover:shadow-lift">
      <div className="flex items-start justify-between">
        <span className="flex size-10 items-center justify-center rounded-xl bg-accent text-accent-foreground transition-colors">
          <Icon className="size-5" />
        </span>
        <span className="inline-flex items-center gap-1 rounded-full bg-success-soft px-2 py-1 text-xs font-semibold text-success">
          <TrendingUp className="size-3" />
          {changePct.toFixed(1)}%
        </span>
      </div>
      <p className="mt-4 text-3xl font-semibold tracking-tight text-foreground tabular-nums">
        {value}
      </p>
      <p className="mt-1 text-sm text-muted-foreground">{label}</p>
    </div>
  );
}
