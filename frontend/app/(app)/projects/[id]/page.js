"use client";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { useApi } from "@/lib/hooks";
import { fmtDate } from "@/lib/format";
import ProjectForm from "@/components/ProjectForm";
import TaskForm from "@/components/TaskForm";
import TaskTable from "@/components/TaskTable";
import { Badge, ConfirmDialog, EmptyState, ErrorMessage, Loading, Modal, PageHeader, Pagination, Progress, RoleBadge } from "@/components/ui";

function MembersModal({ project, onClose, onSaved }) {
  const devs = useApi("/users/developers");
  const [ids, setIds] = useState(project.developers.map((d) => d.id));
  const [error, setError] = useState(null);
  const save = async () => {
    try { await api(`/projects/${project.id}/developers`, { method: "PUT", body: { developer_ids: ids } }); onSaved(); } catch (e) { setError(e); }
  };
  return (
    <Modal title="Project developers" onClose={onClose}>
      <ErrorMessage error={error || devs.error} />
      {devs.loading ? <Loading /> : (
        <div className="multi">
          {devs.data.map((d) => (
            <label key={d.id} className="check"><input type="checkbox" checked={ids.includes(d.id)} onChange={() => setIds(ids.includes(d.id) ? ids.filter((x) => x !== d.id) : [...ids, d.id])} /> {d.name} <span className="muted small">{d.email}</span></label>
          ))}
        </div>
      )}
      <div className="modal-actions"><button className="btn ghost" onClick={onClose}>Cancel</button><button className="btn" onClick={save}>Save</button></div>
    </Modal>
  );
}

export default function ProjectDetailPage({ params }) {
  const { user } = useAuth();
  const router = useRouter();
  const { data: p, loading, error, reload } = useApi(`/projects/${params.id}`);
  const [page, setPage] = useState(1);
  const tasks = useApi("/tasks", { project_id: params.id, page, page_size: 10 });
  const [modal, setModal] = useState(null);

  if (loading) return <Loading />;
  if (error) return <><ErrorMessage error={error} /><Link href="/projects">← Back to projects</Link></>;
  const isAdmin = user.role === "admin";
  const canManage = isAdmin || (user.role === "project_manager" && p.manager?.id === user.id);

  return (
    <>
      <PageHeader title={p.name} subtitle={p.description || "No description"}>
        {canManage && <button className="btn ghost" onClick={() => setModal("members")}>Manage developers</button>}
        {canManage && <button className="btn" onClick={() => setModal("task")}>Add task</button>}
        {isAdmin && <button className="btn ghost" onClick={() => setModal("edit")}>Edit</button>}
        {isAdmin && <button className="btn ghost danger" onClick={() => setModal("delete")}>Delete</button>}
      </PageHeader>
      <div className="card" style={{ marginBottom: 16 }}>
        <dl className="detail-grid" style={{ margin: 0 }}>
          <div><dt>Status</dt><dd><Badge value={p.status} /></dd></div>
          <div><dt>Start date</dt><dd>{fmtDate(p.start_date)}</dd></div>
          <div><dt>End date</dt><dd>{fmtDate(p.end_date)}</dd></div>
          <div><dt>Project manager</dt><dd>{p.manager?.name || "Unassigned"}</dd></div>
          <div><dt>Progress</dt><dd><Progress value={p.progress} /><span className="small muted">{p.completed_count} of {p.task_count} tasks done ({p.progress}%)</span></dd></div>
        </dl>
      </div>
      <div className="card" style={{ marginBottom: 16 }}>
        <h2>Developers ({p.developers.length})</h2>
        {p.developers.length === 0 ? <span className="muted">No developers assigned yet.</span> : (
          <div className="row">{p.developers.map((d) => <span key={d.id} className="badge b-developer">{d.name}</span>)}</div>
        )}
      </div>
      <>
          <h2 style={{ margin: "20px 0 12px" }}>Tasks</h2>
          <ErrorMessage error={tasks.error} onRetry={tasks.reload} />
          {tasks.loading && !tasks.data ? <Loading /> : tasks.data && (tasks.data.items.length === 0 ? (
            <EmptyState title="No tasks to show">{user.role === "developer" ? "You have no tasks in this project." : "Add the first task to this project."}</EmptyState>
          ) : (
            <><TaskTable tasks={tasks.data.items} showProject={false} /><Pagination page={tasks.data.page} pages={tasks.data.pages} total={tasks.data.total} onChange={setPage} /></>
          ))}
      </>
      {modal === "edit" && <ProjectForm project={p} onClose={() => setModal(null)} onSaved={() => { setModal(null); reload(); }} />}
      {modal === "members" && <MembersModal project={p} onClose={() => setModal(null)} onSaved={() => { setModal(null); reload(); }} />}
      {modal === "task" && <TaskForm projects={[p]} defaultProjectId={p.id} onClose={() => setModal(null)} onSaved={() => { setModal(null); tasks.reload(); reload(); }} />}
      {modal === "delete" && <ConfirmDialog title="Delete project" message={`Delete "${p.name}" and all of its tasks?`} onConfirm={async () => { await api(`/projects/${p.id}`, { method: "DELETE" }); router.replace("/projects"); }} onClose={() => setModal(null)} />}
    </>
  );
}
