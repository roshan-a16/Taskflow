"use client";
import { useAuth } from "@/lib/auth";
import { useApi } from "@/lib/hooks";
import { ErrorMessage, Loading, PageHeader } from "@/components/ui";
import AdminDashboard from "@/components/dashboards/AdminDashboard";
import ManagerDashboard from "@/components/dashboards/ManagerDashboard";
import DeveloperDashboard from "@/components/dashboards/DeveloperDashboard";

const CONFIG = {
  admin: { path: "/dashboard/admin", title: "Admin dashboard", sub: "Organisation-wide projects, tasks and team performance", View: AdminDashboard },
  project_manager: { path: "/dashboard/project-manager", title: "Project manager dashboard", sub: "Progress across the projects you manage", View: ManagerDashboard },
  developer: { path: "/dashboard/developer", title: "Developer dashboard", sub: "Your personal task statistics", View: DeveloperDashboard },
};

export default function DashboardPage() {
  const { user } = useAuth();
  const cfg = CONFIG[user.role];
  const { data, loading, error, reload } = useApi(cfg.path);
  return (
    <>
      <PageHeader title={cfg.title} subtitle={`Welcome back, ${user.name}. ${cfg.sub}.`} />
      <ErrorMessage error={error} onRetry={reload} />
      {loading ? <Loading /> : data && <cfg.View d={data} />}
    </>
  );
}
