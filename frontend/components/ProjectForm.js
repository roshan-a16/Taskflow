"use client";
import { useState } from "react";
import { api } from "@/lib/api";
import { useApi } from "@/lib/hooks";
import { PROJECT_STATUSES, todayISO } from "@/lib/format";
import { ErrorMessage, Field, Loading, Modal, fieldErrors } from "@/components/ui";

export default function ProjectForm({ project, onClose, onSaved }) {
  const editing = !!project;
  const managers = useApi("/users/managers");
  const devs = useApi("/users/developers");
  const [form, setForm] = useState({
    name: project?.name || "", description: project?.description || "", status: project?.status || "Planning",
    start_date: project?.start_date || todayISO(), end_date: project?.end_date || "",
    manager_id: project?.manager?.id ? String(project.manager.id) : "", developer_ids: (project?.developers || []).map((d) => d.id),
  });
  const [errors, setErrors] = useState({});
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });
  const toggle = (id) => setForm({ ...form, developer_ids: form.developer_ids.includes(id) ? form.developer_ids.filter((x) => x !== id) : [...form.developer_ids, id] });

  const submit = async (e) => {
    e.preventDefault();
    const errs = {};
    if (form.name.trim().length < 2) errs.name = "Project name must be at least 2 characters";
    if (!form.start_date) errs.start_date = "Start date is required";
    if (!form.end_date) errs.end_date = "End date is required";
    else if (form.start_date && form.end_date < form.start_date) errs.end_date = "End date cannot be before start date";
    setErrors(errs);
    if (Object.keys(errs).length) return;
    setBusy(true); setError(null);
    const body = { ...form, manager_id: form.manager_id ? Number(form.manager_id) : null };
    try {
      await api(editing ? `/projects/${project.id}` : "/projects", { method: editing ? "PUT" : "POST", body });
      onSaved();
    } catch (err) { setError(err); setErrors(fieldErrors(err)); setBusy(false); }
  };

  return (
    <Modal title={editing ? "Edit project" : "New project"} onClose={onClose}>
      {managers.loading || devs.loading ? <Loading /> : (
        <form onSubmit={submit} noValidate>
          <ErrorMessage error={error || managers.error || devs.error} />
          <div className="grid form">
            <div className="span2"><Field label="Project name" error={errors.name}><input value={form.name} onChange={set("name")} /></Field></div>
            <div className="span2"><Field label="Description"><textarea value={form.description} onChange={set("description")} /></Field></div>
            <Field label="Status"><select value={form.status} onChange={set("status")}>{PROJECT_STATUSES.map((s) => <option key={s}>{s}</option>)}</select></Field>
            <Field label="Project manager">
              <select value={form.manager_id} onChange={set("manager_id")}>
                <option value="">Unassigned</option>
                {(managers.data || []).map((m) => <option key={m.id} value={m.id}>{m.name}</option>)}
              </select>
            </Field>
            <Field label="Start date" error={errors.start_date}><input type="date" value={form.start_date} onChange={set("start_date")} /></Field>
            <Field label="End date" error={errors.end_date}><input type="date" value={form.end_date} onChange={set("end_date")} /></Field>
            <div className="span2">
              <Field label="Developers">
                <div className="multi">
                  {(devs.data || []).length === 0 && <span className="muted small">No developers registered yet.</span>}
                  {(devs.data || []).map((d) => (
                    <label key={d.id} className="check"><input type="checkbox" checked={form.developer_ids.includes(d.id)} onChange={() => toggle(d.id)} /> {d.name} <span className="muted small">{d.email}</span></label>
                  ))}
                </div>
              </Field>
            </div>
          </div>
          <div className="modal-actions">
            <button type="button" className="btn ghost" onClick={onClose}>Cancel</button>
            <button className="btn" disabled={busy}>{busy ? "Saving…" : "Save project"}</button>
          </div>
        </form>
      )}
    </Modal>
  );
}
