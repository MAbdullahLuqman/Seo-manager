import type { PageRow } from "./seo-types";

export type NodeStatus = "live" | "progress" | "draft";

export interface SitemapNode {
  /** Full path, e.g. "/blog/keyword-clustering" */
  path: string;
  /** Last segment, e.g. "keyword-clustering" (or "/" for the root) */
  segment: string;
  /** Human label, e.g. "Keyword Clustering" */
  label: string;
  status: NodeStatus;
  impressions: number;
  clicks: number;
  position?: number;
  children: SitemapNode[];
}

function titleize(segment: string) {
  if (!segment) return "Home";
  return segment
    .split("-")
    .map((w) => w.charAt(0).toUpperCase() + w.slice(1))
    .join(" ");
}

function statusFor(row?: PageRow): NodeStatus {
  if (!row) return "draft";
  if (row.position <= 10) return "live";
  if (row.impressions >= 1500) return "progress";
  return "draft";
}

/** Builds a hierarchical sitemap tree out of the flat page rows. */
export function buildSitemapTree(rows: PageRow[]): SitemapNode {
  const root: SitemapNode = {
    path: "/",
    segment: "/",
    label: "Home",
    status: "live",
    impressions: 0,
    clicks: 0,
    children: [],
  };

  const index = new Map<string, SitemapNode>([["/", root]]);

  for (const row of rows) {
    const segments = row.url.split("/").filter(Boolean);
    let parent = root;
    let path = "";
    segments.forEach((segment, i) => {
      path += `/${segment}`;
      let node = index.get(path);
      if (!node) {
        node = {
          path,
          segment,
          label: titleize(segment),
          status: "draft",
          impressions: 0,
          clicks: 0,
          children: [],
        };
        index.set(path, node);
        parent.children.push(node);
      }
      if (i === segments.length - 1) {
        node.status = statusFor(row);
        node.impressions = row.impressions;
        node.clicks = row.clicks;
        node.position = row.position;
      }
      parent = node;
    });
  }

  // Roll impression totals up so section nodes carry their subtree volume.
  const roll = (node: SitemapNode): number => {
    const childTotal = node.children.reduce((sum, c) => sum + roll(c), 0);
    node.impressions += childTotal;
    if (node.children.length && node.status === "draft") node.status = "progress";
    node.children.sort((a, b) => b.impressions - a.impressions);
    return node.impressions;
  };
  roll(root);
  root.status = "live";

  return root;
}

export function countNodes(node: SitemapNode): number {
  return 1 + node.children.reduce((sum, c) => sum + countNodes(c), 0);
}

export function treeDepth(node: SitemapNode): number {
  return node.children.length ? 1 + Math.max(...node.children.map(treeDepth)) : 1;
}
