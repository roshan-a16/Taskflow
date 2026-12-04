"use client";
import { useState } from "react";
import { useAuth } from "@/lib/auth";
import { useApi } from "@/lib/hooks";
import { PRIORITIES, TASK_STATUSES } from "@/lib/format";
import TaskForm from "@/components/TaskForm";
import TaskTable from "@/components/TaskTable";
import { EmptyState, ErrorMessage, Loading, PageHeader, Pagination, useDebounce } from "@/components/ui";

export default function TasksPage() {
  const { user } = useAuth();
  const canCreate = user.role !== "developer";
  const [f, setF] = useState({ q: "", status: "", priority: "", project_id: "", overdue: false, order: "asc" });
  const [page, setPage] = useState(1);
  const dq = useDebounce(f.q);
  const set = (k) => (e) => { setF({ ...f, [k]: k === "overdue" ? e.target.checked : e.target.value }); setPage(1); };
  const { data, loading, error, reload } = useApi("/tasks", { q: dq, status: f.status, priority: f.priority, project_id: f.project_id, overdue: f.overdue ? "true" : "", sort_by: "due_date", order: f.order, page, page_size: 10 });
  const projects = useApi("/projects", { page_size: 100 });
  const [creating, setCreating] = useState(false);

  return (
    <>
      <PageHeader title={user.role === "developer" ? "My tasks" : "Tasks"} subtitle={user.role === "developer" ? "Tasks assigned to you" : "Create, assign and track tasks"}>
        {canCreate && <button className="btn" onClick={() => setCreating(true)} disabled={!projects.data?.items.length}>New task</button>}
      </PageHeader>
      <div className="filters">
        <input placeholder="Search by title…" value={f.q} onChange={set("q")} aria-label="Search tasks" />
        <select value={f.status} onChange={set("status")} aria-label="Filter by status"><option value="">All statuses</option>{TASK_STATUSES.map((s) => <option key={s}>{s}</option>)}</select>
        <select value={f.priority} onChange={set("priority")} aria-label="Filter by priority"><option value="">All priorities</option>{PRIORITIES.map((s) => <option key={s}>{s}</option>)}</select>
        <select value={f.project_id} onChange={set("project_id")} aria-label="Filter by project"><option value="">All projects</option>{(projects.data?.items || []).map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}</select>
        <select value={f.order} onChange={set("order")} aria-label="Sort by due date"><option value="asc">Due date: earliest first</option><option value="desc">Due date: latest first</option></select>
        <label className="check"><input type="checkbox" checked={f.overdue} onChange={set("overdue")} /> Overdue only</label>
      </div>
      <ErrorMessage error={error} onRetry={reload} />
      {loading && !data ? <Loading /> : data && (data.items.length === 0 ? (
        <EmptyState title="No tasks found">{user.role === "developer" ? "Nothing is assigned to you with these filters." : "Adjust the filters or create a new task."}</EmptyState>
      ) : (
        <>
          <TaskTable tasks={data.items} />
          <Pagination page={data.page} pages={data.pages} total={data.total} onChange={setPage} />
        </>
      ))}
      {creating && <TaskForm projects={projects.data.items} onClose={() => setCreating(false)} onSaved={() => { setCreating(false); reload(); }} />}
    </>
  );
}
