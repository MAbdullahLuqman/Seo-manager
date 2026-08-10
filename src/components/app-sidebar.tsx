"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  BarChart3,
  FileSearch,
  Gauge,
  Network,
  Settings,
  Sparkles,
  LogOut,
  Plug,
  ShieldCheck,
} from "lucide-react";
import { useAuth } from "@/context/auth";

const items = [
  { title: "Site Overview", url: "/", icon: Gauge },
  { title: "Visual Sitemap", url: "/sitemap", icon: Network },
  { title: "Page-Level Health", url: "/pages", icon: FileSearch },
  { title: "Keyword Opportunities", url: "/keywords", icon: BarChart3 },
  { title: "Connect Data", url: "/onboarding", icon: Plug },
  { title: "Settings", url: "/settings", icon: Settings },
] as const;

const adminItem = { title: "Admin", url: "/admin", icon: ShieldCheck } as const;

export function AppSidebar() {
  const pathname = usePathname();
  const { user, signOut } = useAuth();
  const displayName = user?.name || "SEO Manager";
  const email = user?.email ?? "Not signed in";
  const navItems = user?.role === "ADMIN" ? [...items, adminItem] : items;
  const initials = displayName
    .split(/\s+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part[0]?.toUpperCase())
    .join("");

  return (
    <aside className="sticky top-0 hidden h-screen w-64 shrink-0 flex-col border-r border-border bg-card md:flex">
      <div className="flex items-center gap-2.5 px-5 py-6">
        <span className="flex size-9 items-center justify-center rounded-xl bg-accent text-accent-foreground">
          <Sparkles className="size-4.5" />
        </span>
        <div className="leading-tight">
          <p className="text-sm font-semibold text-foreground">Searvo</p>
          <p className="text-xs text-muted-foreground">by Klarai</p>
        </div>
      </div>

      <nav className="flex flex-1 flex-col gap-1 px-3">
        {navItems.map((item) => {
          const active = pathname === item.url;
          return (
            <Link
              key={item.url}
              href={item.url}
              className={`flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition-all duration-200 ${
                active
                  ? "bg-accent text-accent-foreground shadow-soft"
                  : "text-muted-foreground hover:bg-secondary hover:text-foreground"
              }`}
            >
              <item.icon className="size-4.5" />
              {item.title}
            </Link>
          );
        })}
      </nav>

      <div className="m-3 rounded-2xl border border-border bg-secondary/60 p-3">
        <div className="flex items-center gap-3">
          <span className="flex size-9 items-center justify-center rounded-full bg-accent text-sm font-semibold text-accent-foreground">
            {initials || "SM"}
          </span>
          <div className="min-w-0 flex-1 leading-tight">
            <p className="truncate text-sm font-medium text-foreground">{displayName}</p>
            <p className="truncate text-xs text-muted-foreground">{email}</p>
          </div>
          <button
            onClick={signOut}
            aria-label="Sign out"
            className="rounded-lg p-1.5 text-muted-foreground transition-colors hover:bg-background hover:text-foreground"
          >
            <LogOut className="size-4" />
          </button>
        </div>
      </div>
    </aside>
  );
}

export function MobileNav() {
  const pathname = usePathname();
  const { user } = useAuth();
  const navItems = user?.role === "ADMIN" ? [...items, adminItem] : items;
  return (
    <nav className="sticky top-0 z-20 flex gap-1 overflow-x-auto border-b border-border bg-card px-3 py-2 md:hidden">
      {navItems.map((item) => (
        <Link
          key={item.url}
          href={item.url}
          className={`flex shrink-0 items-center gap-2 rounded-lg px-3 py-2 text-xs font-medium transition-colors ${
            pathname === item.url
              ? "bg-accent text-accent-foreground"
              : "text-muted-foreground hover:bg-secondary"
          }`}
        >
          <item.icon className="size-4" />
          {item.title}
        </Link>
      ))}
    </nav>
  );
}
