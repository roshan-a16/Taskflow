"use client";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { useApi } from "@/lib/hooks";
import { TASK_STATUSES, fmtDate, fmtDateTime } from "@/lib/format";
import TaskForm from "@/components/TaskForm";
import { Badge, ConfirmDialog, EmptyState, ErrorMessage, Loading, PageHeader, Pagination, RoleBadge } from "@/components/ui";

function Comments({ taskId }) {
  const [page, setPage] = useState(1);
  const { data, loading, error, reload } = useApi(`/tasks/${taskId}/comments`, { page, page_size: 20 });
  const [text, setText] = useState("");
  const [err, setErr] = useState(null);
  const [busy, setBusy] = useState(false);

  const submit = async (e) => {
    e.preventDefault();
    if (!text.trim()) return setErr("Write a comment first");
    setBusy(true); setErr(null);
    try { await api(`/tasks/${taskId}/comments`, { method: "POST", body: { content: text } }); setText(""); page === 1 ? reload() : setPage(1); }
    catch (e2) { setErr(e2); }
    setBusy(false);
  };

  return (
    <div className="card">
      <h2>Comments</h2>
      <ErrorMessage error={error} onRetry={reload} />
      {loading && !data ? <Loading /> : data && (data.items.length === 0 ? <EmptyState title="No comments yet">Start the conversation below.</EmptyState> : (
        <div className="grid" style={{ gap: 10 }}>
          {data.items.map((c) => (
            <div key={c.id} className="comment">
              <header><span><strong>{c.user.name}</strong> <RoleBadge role={c.user.role} /></span><span className="muted">{fmtDateTime(c.created_at)}</span></header>
              <div style={{ whiteSpace: "pre-wrap" }}>{c.content}</div>
            </div>
          ))}
          <Pagination page={data.page} pages={data.pages} total={data.total} onChange={setPage} />
        </div>
      ))}
      <form onSubmit={submit} style={{ marginTop: 14 }} noValidate>
        <ErrorMessage error={err} />
        <textarea value={text} onChange={(e) => setText(e.target.value)} placeholder="Add a comment or progress update…" maxLength={2000} aria-label="New comment" />
        <div style={{ marginTop: 8 }}><button className="btn" disabled={busy}>{busy ? "Posting…" : "Post comment"}</button></div>
      </form>
    </div>
  );
}

function Activity({ taskId, version }) {
  const [page, setPage] = useState(1);
  const { data, loading, error, reload } = useApi(`/tasks/${taskId}/activity`, { page, page_size: 10, v: version });
  return (
    <div className="card">
      <h2>Activity history</h2>
      <ErrorMessage error={error} onRetry={reload} />
      {loading && !data ? <Loading /> : data && (data.items.length === 0 ? <EmptyState title="No activity yet" /> : (
        <>
          <ul className="timeline">
            {data.items.map((a) => (
              <li key={a.id}>
                <div>{a.details}</div>
                <div className="small muted">by <strong>{a.user.name}</strong> · {fmtDateTime(a.created_at)}</div>
              </li>
            ))}
          </ul>
          <Pagination page={data.page} pages={data.pages} total={data.total} onChange={setPage} />
        </>
      ))}
    </div>
  );
}

export default function TaskDetailPage({ params }) {
  const { user } = useAuth();
  const router = useRouter();
  const { data: t, loading, error, reload, } = useApi(`/tasks/${params.id}`);
  const [modal, setModal] = useState(null);
  const [version, setVersion] = useState(0);
  const [statusErr, setStatusErr] = useState(null);

  if (loading && !t) return <Loading />;
  if (error) return <><ErrorMessage error={error} /><Link href="/tasks">← Back to tasks</Link></>;
  const isDev = user.role === "developer";
  const options = isDev ? TASK_STATUSES.filter((s) => s !== "Completed") : TASK_STATUSES;
  const locked = isDev && t.status === "Completed";

  const changeStatus = async (status) => {
    setStatusErr(null);
    try { await api(`/tasks/${t.id}/status`, { method: "PATCH", body: { status } }); await reload(); setVersion((v) => v + 1); }
    catch (e) { setStatusErr(e); }
  };

  return (
    <>
      <p className="small"><Link href="/tasks">← Tasks</Link> / <Link href={`/projects/${t.project.id}`}>{t.project.name}</Link></p>
      <PageHeader title={t.title} subtitle={`Task #${t.id}`}>
        {!isDev && <button className="btn ghost" onClick={() => setModal("edit")}>Edit</button>}
        {!isDev && <button className="btn ghost danger" onClick={() => setModal("delete")}>Delete</button>}
      </PageHeader>
      <div className="grid" style={{ gap: 16 }}>
        <div className="card">
          <p style={{ marginTop: 0, whiteSpace: "pre-wrap" }}>{t.description || <span className="muted">No description.</span>}</p>
          <dl className="detail-grid">
            <div><dt>Status</dt><dd><Badge value={t.status} /> {t.is_overdue && <Badge value="overdue" label="Overdue" />}</dd></div>
            <div><dt>Priority</dt><dd><Badge value={t.priority} /></dd></div>
            <div><dt>Assigned developer</dt><dd>{t.assignee?.name || "Unassigned"}</dd></div>
            <div><dt>Project</dt><dd>{t.project.name}</dd></div>
            <div><dt>Start date</dt><dd>{fmtDate(t.start_date)}</dd></div>
            <div><dt>Due date</dt><dd>{fmtDate(t.due_date)}</dd></div>
            <div><dt>Created</dt><dd>{fmtDateTime(t.created_at)}</dd></div>
            <div><dt>Last updated</dt><dd>{fmtDateTime(t.updated_at)}</dd></div>
            <div><dt>Created by</dt><dd>{t.created_by?.name || "-"}</dd></div>
          </dl>
          <hr style={{ border: 0, borderTop: "1px solid var(--line)", margin: "16px 0" }} />
          <ErrorMessage error={statusErr} />
          <div className="row">
            <label htmlFor="status" style={{ fontWeight: 600 }}>{isDev ? "Update progress" : "Change status"}</label>
            <select id="status" style={{ width: "auto" }} value={t.status} disabled={locked} onChange={(e) => changeStatus(e.target.value)}>
              {!options.includes(t.status) && <option>{t.status}</option>}
              {options.map((s) => <option key={s}>{s}</option>)}
            </select>
            {isDev && t.status !== "In Review" && !locked && <button className="btn sm" onClick={() => changeStatus("In Review")}>Submit for review</button>}
            {locked && <span className="small muted">Completed tasks can only be reopened by a manager.</span>}
          </div>
        </div>
        <div className="grid two">
          <Comments taskId={t.id} />
          <Activity taskId={t.id} version={version} />
        </div>
      </div>
      {modal === "edit" && <TaskForm task={t} projects={[t.project]} onClose={() => setModal(null)} onSaved={() => { setModal(null); reload(); setVersion((v) => v + 1); }} />}
      {modal === "delete" && <ConfirmDialog title="Delete task" message={`Delete "${t.title}"? Its comments and history are removed too.`} onConfirm={async () => { await api(`/tasks/${t.id}`, { method: "DELETE" }); router.replace("/tasks"); }} onClose={() => setModal(null)} />}
    </>
  );
}
