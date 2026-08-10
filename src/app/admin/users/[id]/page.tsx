import { AdminShell, AdminUserDetail } from "../../admin-components";

export default async function AdminUserDetailPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  return (
    <AdminShell title="User detail">
      <AdminUserDetail userId={id} />
    </AdminShell>
  );
}
