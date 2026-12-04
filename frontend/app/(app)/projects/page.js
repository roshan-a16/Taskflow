"use client";
import Link from "next/link";
import { useState } from "react";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { useApi } from "@/lib/hooks";
import { PROJECT_STATUSES, fmtDate } from "@/lib/format";
import ProjectForm from "@/components/ProjectForm";
import { Badge, ConfirmDialog, EmptyState, ErrorMessage, Loading, PageHeader, Pagination, Progress, useDebounce } from "@/components/ui";

export default function ProjectsPage() {
  const { user } = useAuth();
  const isAdmin = user.role === "admin";
  const [q, setQ] = useState("");
  const [status, setStatus] = useState("");
  const [page, setPage] = useState(1);
  const dq = useDebounce(q);
  const { data, loading, error, reload } = useApi("/projects", { q: dq, status, page, page_size: 10 });
  const [editing, setEditing] = useState(null);
  const [deleting, setDeleting] = useState(null);

  return (
    <>
      <PageHeader title="Projects" subtitle={isAdmin ? "Create and manage every project" : user.role === "project_manager" ? "Projects you manage" : "Projects you are a member of"}>
        {isAdmin && <button className="btn" onClick={() => setEditing({})}>New project</button>}
      </PageHeader>
      <div className="filters">
        <input placeholder="Search projects…" value={q} onChange={(e) => { setQ(e.target.value); setPage(1); }} aria-label="Search projects" />
        <select value={status} onChange={(e) => { setStatus(e.target.value); setPage(1); }} aria-label="Filter by status">
          <option value="">All statuses</option>{PROJECT_STATUSES.map((s) => <option key={s}>{s}</option>)}
        </select>
      </div>
      <ErrorMessage error={error} onRetry={reload} />
      {loading && !data ? <Loading /> : data && (data.items.length === 0 ? (
        <EmptyState title="No projects found">{isAdmin ? "Create your first project to get started." : "You have not been assigned to any project yet."}</EmptyState>
      ) : (
        <>
          <div className="table-wrap">
            <table>
              <thead><tr><th>Project</th><th>Status</th><th>Manager</th><th>Team</th><th>Dates</th><th>Progress</th>{isAdmin && <th></th>}</tr></thead>
              <tbody>
                {data.items.map((p) => (
                  <tr key={p.id}>
                    <td><Link href={`/projects/${p.id}`} className="title">{p.name}</Link></td>
                    <td><Badge value={p.status} /></td>
                    <td>{p.manager?.name || <span className="muted">Unassigned</span>}</td>
                    <td>{p.developers.length} dev{p.developers.length === 1 ? "" : "s"}</td>
                    <td className="small">{fmtDate(p.start_date)} – {fmtDate(p.end_date)}</td>
                    <td style={{ minWidth: 120 }}><Progress value={p.progress} /><span className="small muted">{p.completed_count}/{p.task_count} tasks</span></td>
                    {isAdmin && (
                      <td className="right"><div className="row" style={{ justifyContent: "flex-end" }}>
                        <button className="btn sm ghost" onClick={() => setEditing(p)}>Edit</button>
                        <button className="btn sm ghost danger" onClick={() => setDeleting(p)}>Delete</button>
                      </div></td>
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <Pagination page={data.page} pages={data.pages} total={data.total} onChange={setPage} />
        </>
      ))}
      {editing && <ProjectForm project={editing.id ? editing : null} onClose={() => setEditing(null)} onSaved={() => { setEditing(null); reload(); }} />}
      {deleting && (
        <ConfirmDialog title="Delete project" message={`Delete "${deleting.name}" and all of its tasks, comments and activity? This cannot be undone.`}
          onConfirm={async () => { await api(`/projects/${deleting.id}`, { method: "DELETE" }); reload(); }} onClose={() => setDeleting(null)} />
      )}
    </>
  );
}
