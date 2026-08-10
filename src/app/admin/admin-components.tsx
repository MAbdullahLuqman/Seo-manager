"use client";

import Link from "next/link";
import { useEffect, useMemo, useState } from "react";
import { AlertTriangle, ShieldCheck } from "lucide-react";
import { apiRequest } from "@/lib/api-client";

const adminNavItems: Array<{ href: string; label: string }> = [
  { href: "/admin", label: "Overview" },
  { href: "/admin/users", label: "Users" },
  { href: "/admin/signups", label: "Signups" },
  { href: "/admin/imports", label: "Imports" },
  { href: "/admin/system", label: "System" },
];

type LoadState<T> =
  { status: "loading" } | { status: "error"; message: string } | { status: "ready"; data: T };

interface Summary {
  total_registered_users: number;
  new_signups_today: number;
  new_signups_7_days: number;
  new_signups_30_days: number;
  verified_users: number;
  users_completed_onboarding: number;
  total_projects: number;
  total_keyword_imports: number;
  completed_analyses: number;
  failed_analyses: number;
  total_generated_opportunities: number;
  completed_tasks: number;
}

interface AdminUser {
  id: string;
  name: string | null;
  email: string;
  company_name: string | null;
  role: string;
  plan: string;
  account_status: string;
  auth_provider: string;
  signup_source: string | null;
  created_at: string | null;
  email_verified_at: string | null;
  last_login_at: string | null;
  last_active_at: string | null;
  onboarding_completed: boolean;
  project_count: number;
  imported_dataset_count: number;
}

interface EventRow {
  id: string;
  user_id: string | null;
  project_id: string | null;
  event_name: string;
  metadata: Record<string, string | number | boolean | null>;
  created_at: string | null;
}

interface ImportRow {
  id: string;
  user_id: string | null;
  project_id: string | null;
  original_filename: string;
  valid_rows: number;
  rejected_rows: number;
  status: string;
  error_message: string | null;
  created_at: string | null;
  completed_at: string | null;
}

function useAdminData<T>(path: string): LoadState<T> {
  const [state, setState] = useState<LoadState<T>>({ status: "loading" });

  useEffect(() => {
    let mounted = true;
    setState({ status: "loading" });
    apiRequest<T>(path)
      .then((data) => mounted && setState({ status: "ready", data }))
      .catch((error: Error) => mounted && setState({ status: "error", message: error.message }));
    return () => {
      mounted = false;
    };
  }, [path]);

  return state;
}

export function AdminShell({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <div className="space-y-6">
      <header className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <p className="text-sm text-muted-foreground">Searvo by Klarai</p>
          <h1 className="text-2xl font-semibold tracking-tight text-foreground">{title}</h1>
        </div>
        <nav className="flex flex-wrap gap-2 text-sm">
          {adminNavItems.map((item) => (
            <Link
              key={item.href}
              href={item.href}
              className="rounded-lg border border-border px-3 py-2 text-muted-foreground hover:bg-secondary hover:text-foreground"
            >
              {item.label}
            </Link>
          ))}
        </nav>
      </header>
      {children}
    </div>
  );
}

function StateFrame<T>({
  state,
  children,
}: {
  state: LoadState<T>;
  children: (data: T) => React.ReactNode;
}) {
  if (state.status === "loading") {
    return (
      <div className="rounded-2xl border border-border bg-card p-6 text-sm text-muted-foreground">
        Loading admin data...
      </div>
    );
  }
  if (state.status === "error") {
    const denied = state.message.includes("403");
    return (
      <div className="rounded-2xl border border-border bg-card p-6 text-sm text-muted-foreground">
        <div className="mb-2 flex items-center gap-2 font-medium text-foreground">
          {denied ? <ShieldCheck className="size-4" /> : <AlertTriangle className="size-4" />}
          {denied ? "Permission denied" : "Admin data unavailable"}
        </div>
        {denied ? "Your account is not allowed to view this admin area." : state.message}
      </div>
    );
  }
  return <>{children(state.data)}</>;
}

export function AdminOverview() {
  const state = useAdminData<Summary>("/api/admin/summary");
  const cards = useMemo(
    () => [
      ["Total users", "total_registered_users"],
      ["Today", "new_signups_today"],
      ["7 days", "new_signups_7_days"],
      ["30 days", "new_signups_30_days"],
      ["Verified users", "verified_users"],
      ["Onboarded", "users_completed_onboarding"],
      ["Projects", "total_projects"],
      ["Imports", "total_keyword_imports"],
      ["Analyses done", "completed_analyses"],
      ["Analyses failed", "failed_analyses"],
      ["Opportunities", "total_generated_opportunities"],
      ["Completed tasks", "completed_tasks"],
    ],
    [],
  );
  return (
    <StateFrame state={state}>
      {(data) => (
        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
          {cards.map(([label, key]) => (
            <div key={key} className="rounded-2xl border border-border bg-card p-5 shadow-soft">
              <p className="text-sm text-muted-foreground">{label}</p>
              <p className="mt-3 text-2xl font-semibold text-foreground">
                {Number(data[key as keyof Summary]).toLocaleString()}
              </p>
            </div>
          ))}
        </div>
      )}
    </StateFrame>
  );
}

export function AdminUsers() {
  const state = useAdminData<{ items: AdminUser[]; total: number }>(
    "/api/admin/users?page_size=50",
  );
  return (
    <StateFrame state={state}>
      {(data) => (
        <AdminTable empty="No users found.">
          <thead>
            <tr>
              {[
                "Name",
                "Email",
                "Company",
                "Role",
                "Plan",
                "Status",
                "Signup",
                "Last login",
                "Onboarding",
                "Projects",
                "Imports",
              ].map((heading) => (
                <th key={heading}>{heading}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {data.items.map((user) => (
              <tr key={user.id}>
                <td>
                  <Link
                    href={`/admin/users/${user.id}`}
                    className="text-foreground hover:underline"
                  >
                    {user.name || "Unnamed"}
                  </Link>
                </td>
                <td>{user.email}</td>
                <td>{user.company_name || "-"}</td>
                <td>{user.role}</td>
                <td>{user.plan}</td>
                <td>{user.account_status}</td>
                <td>{formatDate(user.created_at)}</td>
                <td>{formatDate(user.last_login_at)}</td>
                <td>{user.onboarding_completed ? "Done" : "Not done"}</td>
                <td>{user.project_count}</td>
                <td>{user.imported_dataset_count}</td>
              </tr>
            ))}
          </tbody>
        </AdminTable>
      )}
    </StateFrame>
  );
}

export function AdminUserDetail({ userId }: { userId: string }) {
  const state = useAdminData<{
    user: AdminUser;
    projects: Array<{
      id: string;
      name: string;
      domain: string;
      status: string;
      created_at: string | null;
    }>;
    recent_events: EventRow[];
  }>(`/api/admin/users/${userId}`);
  return (
    <StateFrame state={state}>
      {(data) => (
        <div className="space-y-4">
          <div className="rounded-2xl border border-border bg-card p-5 shadow-soft">
            <h2 className="text-lg font-semibold text-foreground">
              {data.user.name || data.user.email}
            </h2>
            <p className="text-sm text-muted-foreground">{data.user.email}</p>
            <div className="mt-4 grid gap-3 text-sm sm:grid-cols-3">
              <Info label="Role" value={data.user.role} />
              <Info label="Plan" value={data.user.plan} />
              <Info label="Status" value={data.user.account_status} />
              <Info label="Signup" value={formatDate(data.user.created_at)} />
              <Info label="Last login" value={formatDate(data.user.last_login_at)} />
              <Info
                label="Onboarding"
                value={data.user.onboarding_completed ? "Done" : "Not done"}
              />
            </div>
          </div>
          <SimpleList
            title="Projects"
            rows={data.projects.map(
              (project) => `${project.name} · ${project.domain} · ${project.status}`,
            )}
          />
          <SimpleList
            title="Recent activity"
            rows={data.recent_events.map(
              (event) => `${formatDate(event.created_at)} · ${event.event_name}`,
            )}
          />
        </div>
      )}
    </StateFrame>
  );
}

export function AdminSignups() {
  const state = useAdminData<{ items: EventRow[] }>("/api/admin/signups?page_size=50");
  return <EventTable state={state} empty="No signup events found." />;
}

export function AdminImports() {
  const state = useAdminData<{ items: ImportRow[] }>("/api/admin/imports?page_size=50");
  return (
    <StateFrame state={state}>
      {(data) => (
        <AdminTable empty="No imports found.">
          <thead>
            <tr>
              {["File", "Status", "Valid", "Rejected", "Imported", "Completed", "Error"].map(
                (heading) => (
                  <th key={heading}>{heading}</th>
                ),
              )}
            </tr>
          </thead>
          <tbody>
            {data.items.map((row) => (
              <tr key={row.id}>
                <td>{row.original_filename}</td>
                <td>{row.status}</td>
                <td>{row.valid_rows}</td>
                <td>{row.rejected_rows}</td>
                <td>{formatDate(row.created_at)}</td>
                <td>{formatDate(row.completed_at)}</td>
                <td>{row.error_message || "-"}</td>
              </tr>
            ))}
          </tbody>
        </AdminTable>
      )}
    </StateFrame>
  );
}

export function AdminSystem() {
  const state = useAdminData<{ status: string; database: string; users: number }>(
    "/api/admin/system/health",
  );
  return (
    <StateFrame state={state}>
      {(data) => (
        <div className="rounded-2xl border border-border bg-card p-5 shadow-soft">
          <h2 className="text-lg font-semibold text-foreground">System health</h2>
          <div className="mt-4 grid gap-3 text-sm sm:grid-cols-3">
            <Info label="API" value={data.status} />
            <Info label="Database" value={data.database} />
            <Info label="Users" value={String(data.users)} />
          </div>
        </div>
      )}
    </StateFrame>
  );
}

function EventTable({ state, empty }: { state: LoadState<{ items: EventRow[] }>; empty: string }) {
  return (
    <StateFrame state={state}>
      {(data) => (
        <AdminTable empty={empty}>
          <thead>
            <tr>
              {["Event", "User", "Project", "Created"].map((heading) => (
                <th key={heading}>{heading}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {data.items.map((event) => (
              <tr key={event.id}>
                <td>{event.event_name}</td>
                <td>{event.user_id || "-"}</td>
                <td>{event.project_id || "-"}</td>
                <td>{formatDate(event.created_at)}</td>
              </tr>
            ))}
          </tbody>
        </AdminTable>
      )}
    </StateFrame>
  );
}

function AdminTable({ children, empty }: { children: React.ReactNode; empty: string }) {
  return (
    <div
      aria-label={empty}
      className="overflow-x-auto rounded-2xl border border-border bg-card shadow-soft"
    >
      <table className="w-full min-w-[900px] text-left text-sm [&_td]:border-t [&_td]:border-border [&_td]:px-4 [&_td]:py-3 [&_td]:text-muted-foreground [&_th]:px-4 [&_th]:py-3 [&_th]:font-medium [&_th]:text-foreground">
        {children}
      </table>
    </div>
  );
}

function Info({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-xl bg-secondary/60 p-3">
      <p className="text-xs text-muted-foreground">{label}</p>
      <p className="mt-1 font-medium text-foreground">{value}</p>
    </div>
  );
}

function SimpleList({ title, rows }: { title: string; rows: string[] }) {
  return (
    <div className="rounded-2xl border border-border bg-card p-5 shadow-soft">
      <h2 className="text-lg font-semibold text-foreground">{title}</h2>
      {rows.length ? (
        <ul className="mt-3 space-y-2 text-sm text-muted-foreground">
          {rows.map((row) => (
            <li key={row}>{row}</li>
          ))}
        </ul>
      ) : (
        <p className="mt-3 text-sm text-muted-foreground">No records yet.</p>
      )}
    </div>
  );
}

function formatDate(value: string | null) {
  if (!value) return "-";
  return new Intl.DateTimeFormat(undefined, { dateStyle: "medium", timeStyle: "short" }).format(
    new Date(value),
  );
}
