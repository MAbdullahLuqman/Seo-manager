import { AdminOverview, AdminShell } from "./admin-components";

export default function AdminPage() {
  return (
    <AdminShell title="Admin overview">
      <AdminOverview />
    </AdminShell>
  );
}
