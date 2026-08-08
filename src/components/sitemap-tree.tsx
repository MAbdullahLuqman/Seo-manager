"use client";

import { useEffect, useRef } from "react";
import { ChevronDown, FileText, Folder, Home, Layers } from "lucide-react";
import type { NodeStatus, SitemapNode } from "@/lib/sitemap-tree";
import { formatNumber } from "@/lib/seo-api";

const statusStyles: Record<NodeStatus, { label: string; className: string }> = {
  live: { label: "LIVE", className: "bg-success-soft text-success" },
  progress: { label: "IN PROG", className: "bg-warning-soft text-warning" },
  draft: { label: "DRAFT", className: "bg-secondary text-muted-foreground" },
};

function NodeCard({
  node,
  depth,
  selected,
  onSelect,
}: {
  node: SitemapNode;
  depth: number;
  selected: string | null;
  onSelect: (path: string) => void;
}) {
  const status = statusStyles[node.status];
  const isSelected = selected === node.path;
  const Icon = depth === 0 ? Home : node.children.length ? Folder : FileText;

  return (
    <button
      onClick={() => onSelect(node.path)}
      className={`w-60 shrink-0 overflow-hidden rounded-xl border bg-card text-left shadow-soft transition-all duration-200 hover:-translate-y-0.5 hover:shadow-lift ${
        isSelected ? "border-primary ring-2 ring-ring/30" : "border-border"
      }`}
    >
      <span className="flex items-center gap-2 border-b border-border px-3 py-2.5">
        <Icon className="size-4 shrink-0 text-primary" />
        <span className="flex-1 truncate text-sm font-semibold text-foreground">{node.label}</span>
        {node.children.length > 0 && (
          <span className="rounded-md bg-secondary px-1.5 py-0.5 text-[10px] font-semibold tabular-nums text-muted-foreground">
            {node.children.length}
          </span>
        )}
      </span>
      <span className="flex items-center justify-between gap-2 px-3 py-2">
        <code className="truncate font-mono text-xs text-muted-foreground">{node.path}</code>
        <span
          className={`shrink-0 rounded-md px-1.5 py-0.5 font-mono text-[10px] font-bold tracking-tight ${status.className}`}
        >
          {status.label}
        </span>
      </span>
    </button>
  );
}

/** Deep levels stack vertically with elbow connectors so wide sites stay readable. */
function VerticalBranch({
  node,
  depth,
  selected,
  onSelect,
}: {
  node: SitemapNode;
  depth: number;
  selected: string | null;
  onSelect: (path: string) => void;
}) {
  return (
    <li className="relative pl-8">
      {/* elbow into the parent's vertical rail */}
      <span className="absolute left-0 top-0 h-[1.85rem] w-px bg-border" aria-hidden />
      <span className="absolute left-0 top-[1.85rem] h-px w-8 bg-border" aria-hidden />
      <NodeCard node={node} depth={depth} selected={selected} onSelect={onSelect} />
      {node.children.length > 0 && (
        <ul className="relative mt-3 flex flex-col gap-3">
          <span className="absolute left-0 top-0 h-full w-px bg-border" aria-hidden />
          {node.children.map((child) => (
            <VerticalBranch
              key={child.path}
              node={child}
              depth={depth + 1}
              selected={selected}
              onSelect={onSelect}
            />
          ))}
        </ul>
      )}
    </li>
  );
}

/** Top two levels fan out left-to-right, mirroring a classic sitemap diagram. */
function TopBranch({
  node,
  depth,
  selected,
  onSelect,
  isFirst = true,
  isLast = true,
}: {
  node: SitemapNode;
  depth: number;
  selected: string | null;
  onSelect: (path: string) => void;
  isFirst?: boolean;
  isLast?: boolean;
}) {
  const hasChildren = node.children.length > 0;

  return (
    <li className="relative flex flex-col items-center px-4">
      {depth > 0 && (
        <>
          {!isFirst && (
            <span className="absolute left-0 right-1/2 top-0 h-px bg-border" aria-hidden />
          )}
          {!isLast && (
            <span className="absolute left-1/2 right-0 top-0 h-px bg-border" aria-hidden />
          )}
          <span className="h-8 w-px bg-border" aria-hidden />
        </>
      )}
      <NodeCard node={node} depth={depth} selected={selected} onSelect={onSelect} />
      {hasChildren && depth === 0 && (
        <>
          <span className="h-8 w-px bg-border" aria-hidden />
          <ul className="relative flex items-start">
            {node.children.map((child, i) => (
              <TopBranch
                key={child.path}
                node={child}
                depth={1}
                selected={selected}
                onSelect={onSelect}
                isFirst={i === 0}
                isLast={i === node.children.length - 1}
              />
            ))}
          </ul>
        </>
      )}
      {hasChildren && depth > 0 && (
        <>
          <span className="h-6 w-px bg-border" aria-hidden />
          <ul className="relative flex w-60 flex-col gap-3">
            <span className="absolute left-0 top-0 h-full w-px bg-border" aria-hidden />
            {node.children.map((child) => (
              <VerticalBranch
                key={child.path}
                node={child}
                depth={depth + 1}
                selected={selected}
                onSelect={onSelect}
              />
            ))}
          </ul>
        </>
      )}
    </li>
  );
}

export function SitemapTree({
  root,
  selected,
  onSelect,
}: {
  root: SitemapNode;
  selected: string | null;
  onSelect: (path: string) => void;
}) {
  const scroller = useRef<HTMLDivElement>(null);

  // Start with the root node centred; the tree can be wider than the viewport.
  useEffect(() => {
    const el = scroller.current;
    if (!el) return;
    const id = requestAnimationFrame(() => {
      el.scrollLeft = (el.scrollWidth - el.clientWidth) / 2;
    });
    return () => cancelAnimationFrame(id);
  }, [root]);

  return (
    <div
      ref={scroller}
      className="min-w-0 overflow-x-auto rounded-2xl border border-border bg-secondary/40 p-8"
    >
      <ul className="flex w-max">
        <TopBranch node={root} depth={0} selected={selected} onSelect={onSelect} />
      </ul>
    </div>
  );
}

export function NodeInspector({ node }: { node: SitemapNode | null }) {
  if (!node) {
    return (
      <div className="rounded-2xl border border-dashed border-border bg-card p-5 text-sm text-muted-foreground">
        <Layers className="mb-2 size-5" />
        Select a node in the sitemap to inspect its metrics.
      </div>
    );
  }

  const rows = [
    { label: "Path", value: node.path },
    { label: "Impressions", value: formatNumber(node.impressions) },
    { label: "Clicks", value: node.clicks ? formatNumber(node.clicks) : "—" },
    { label: "Avg. position", value: node.position ? node.position.toFixed(1) : "—" },
    { label: "Child pages", value: String(node.children.length) },
  ];

  return (
    <div className="h-fit rounded-2xl border border-border bg-card p-5 shadow-soft lg:sticky lg:top-6">
      <div className="flex items-center gap-2">
        <ChevronDown className="size-4 text-primary" />
        <h2 className="text-base font-semibold text-foreground">{node.label}</h2>
      </div>
      <dl className="mt-4 space-y-2.5">
        {rows.map((r) => (
          <div key={r.label} className="flex items-baseline justify-between gap-4 text-sm">
            <dt className="text-muted-foreground">{r.label}</dt>
            <dd className="truncate font-medium tabular-nums text-foreground">{r.value}</dd>
          </div>
        ))}
      </dl>
    </div>
  );
}
