"use client";
import Link from "next/link";
import { Badge, EmptyState, StatCard } from "@/components/ui";
import { fmtDate } from "@/lib/format";

export const STATUS_COLORS = ["#94a3a0", "#2f6fb5", "#d49a2a", "#1f8a52"];
export const PRIORITY_COLORS = ["#94a3a0", "#2f6fb5", "#d49a2a", "#b42318"];

export function CoreStats({ d, extra }) {
  return (
    <div className="grid stats">
      <StatCard label="Total projects" value={d.total_projects} />
      <StatCard label="Total assigned tasks" value={d.total_tasks} />
      {extra}
      <StatCard label="Pending" value={d.pending} />
      <StatCard label="In progress" value={d.in_progress} tone="info" />
      <StatCard label="In review" value={d.in_review} tone="warn" />
      <StatCard label="Completed" value={d.completed} tone="ok" />
      <StatCard label="Overdue" value={d.overdue} tone="danger" />
      <StatCard label="Completion" value={`${d.completion_percentage}%`} tone="ok" />
    </div>
  );
}

export function Upcoming({ tasks }) {
  return (
    <div className="card">
      <h2>Upcoming deadlines</h2>
      {!tasks.length ? <EmptyState title="No open tasks">Nothing is due.</EmptyState> : (
        <div className="table-wrap" style={{ border: 0 }}>
          <table>
            <thead><tr><th>Task</th><th>Project</th><th>Due</th><th>Priority</th></tr></thead>
            <tbody>
              {tasks.map((t) => (
                <tr key={t.id}>
                  <td><Link href={`/tasks/${t.id}`} className="title">{t.title}</Link></td>
                  <td>{t.project.name}</td>
                  <td>{fmtDate(t.due_date)} {t.is_overdue && <Badge value="overdue" label="Overdue" />}</td>
                  <td><Badge value={t.priority} /></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
