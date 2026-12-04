"use client";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { PRIORITIES, TASK_STATUSES, todayISO } from "@/lib/format";
import { ErrorMessage, Field, Modal, fieldErrors } from "@/components/ui";

/** Create/edit a task. `projects` = list of projects the user may add tasks to; `task` = existing task when editing. */
export default function TaskForm({ task, projects, defaultProjectId, onClose, onSaved }) {
  const editing = !!task;
  const [form, setForm] = useState({
    title: task?.title || "", description: task?.description || "",
    project_id: String(task?.project.id || defaultProjectId || projects[0]?.id || ""),
    assignee_id: task?.assignee ? String(task.assignee.id) : "", priority: task?.priority || "Medium", status: task?.status || "Pending",
    start_date: task?.start_date || todayISO(), due_date: task?.due_date || "",
  });
  const [developers, setDevelopers] = useState([]);
  const [errors, setErrors] = useState({});
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  // Only developers that belong to the chosen project can be assigned.
  useEffect(() => {
    if (!form.project_id) return;
    api(`/projects/${form.project_id}`).then((p) => {
      setDevelopers(p.developers);
      setForm((f) => (p.developers.some((d) => String(d.id) === f.assignee_id) ? f : { ...f, assignee_id: "" }));
    }).catch(setError);
  }, [form.project_id]);

  const submit = async (e) => {
    e.preventDefault();
    const errs = {};
    if (form.title.trim().length < 2) errs.title = "Title must be at least 2 characters";
    if (!form.project_id) errs.project_id = "Select a project";
    if (!form.due_date) errs.due_date = "Due date is required";
    else if (form.start_date && form.due_date < form.start_date) errs.due_date = "Due date cannot be before the start date";
    setErrors(errs);
    if (Object.keys(errs).length) return;
    setBusy(true); setError(null);
    const body = {
      title: form.title, description: form.description, priority: form.priority, status: form.status,
      assignee_id: form.assignee_id ? Number(form.assignee_id) : null, start_date: form.start_date, due_date: form.due_date,
    };
    if (!editing) body.project_id = Number(form.project_id);
    try {
      await api(editing ? `/tasks/${task.id}` : "/tasks", { method: editing ? "PUT" : "POST", body });
      onSaved();
    } catch (err) { setError(err); setErrors(fieldErrors(err)); setBusy(false); }
  };

  return (
    <Modal title={editing ? "Edit task" : "New task"} onClose={onClose}>
      <form onSubmit={submit} noValidate>
        <ErrorMessage error={error} />
        <div className="grid form">
          <div className="span2"><Field label="Title" error={errors.title}><input value={form.title} onChange={set("title")} /></Field></div>
          <div className="span2"><Field label="Description"><textarea value={form.description} onChange={set("description")} /></Field></div>
          <Field label="Project" error={errors.project_id}>
            <select value={form.project_id} onChange={set("project_id")} disabled={editing}>
              {projects.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
            </select>
          </Field>
          <Field label="Assign to developer">
            <select value={form.assignee_id} onChange={set("assignee_id")}>
              <option value="">Unassigned</option>
              {developers.map((d) => <option key={d.id} value={d.id}>{d.name}</option>)}
            </select>
          </Field>
          <Field label="Priority"><select value={form.priority} onChange={set("priority")}>{PRIORITIES.map((p) => <option key={p}>{p}</option>)}</select></Field>
          <Field label="Status"><select value={form.status} onChange={set("status")}>{TASK_STATUSES.map((s) => <option key={s}>{s}</option>)}</select></Field>
          <Field label="Start date" error={errors.start_date}><input type="date" value={form.start_date} onChange={set("start_date")} /></Field>
          <Field label="Due date" error={errors.due_date}><input type="date" value={form.due_date} onChange={set("due_date")} /></Field>
        </div>
        {developers.length === 0 && form.project_id && <p className="small muted">This project has no developers yet. Add developers to the project to assign tasks.</p>}
        <div className="modal-actions">
          <button type="button" className="btn ghost" onClick={onClose}>Cancel</button>
          <button className="btn" disabled={busy}>{busy ? "Saving…" : "Save task"}</button>
        </div>
      </form>
    </Modal>
  );
}
