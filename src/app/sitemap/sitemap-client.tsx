"use client";

import { useMemo, useState } from "react";
import { NodeInspector, SitemapTree } from "@/components/sitemap-tree";
import { buildSitemapTree, countNodes, treeDepth, type SitemapNode } from "@/lib/sitemap-tree";
import type { PageRow } from "@/lib/seo-types";

function findNode(node: SitemapNode, path: string): SitemapNode | null {
  if (node.path === path) return node;
  for (const child of node.children) {
    const hit = findNode(child, path);
    if (hit) return hit;
  }
  return null;
}

export function SitemapClient({ rows }: { rows: PageRow[] }) {
  const root = useMemo(() => buildSitemapTree(rows), [rows]);
  const [selected, setSelected] = useState<string | null>("/");
  const active = selected ? findNode(root, selected) : null;

  const stats = [
    { label: "URLs mapped", value: countNodes(root) },
    { label: "Depth levels", value: treeDepth(root) },
    { label: "Top sections", value: root.children.length },
  ];

  return (
    <>
      <div className="grid gap-4 sm:grid-cols-3">
        {stats.map((stat) => (
          <div
            key={stat.label}
            className="rounded-2xl border border-border bg-card p-5 shadow-soft"
          >
            <p className="text-3xl font-semibold tabular-nums text-foreground">{stat.value}</p>
            <p className="mt-1 text-sm text-muted-foreground">{stat.label}</p>
          </div>
        ))}
      </div>

      <div className="grid min-w-0 gap-4 lg:grid-cols-[minmax(0,1fr)_18rem]">
        <SitemapTree root={root} selected={selected} onSelect={setSelected} />
        <NodeInspector node={active} />
      </div>
    </>
  );
}
