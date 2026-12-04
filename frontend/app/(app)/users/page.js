"use client";
import { useState } from "react";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { useApi } from "@/lib/hooks";
import { ROLE_LABELS, fmtDate } from "@/lib/format";
import { RoleGate } from "@/components/Shell";
import { Badge, ConfirmDialog, EmptyState, ErrorMessage, Field, Loading, Modal, PageHeader, Pagination, RoleBadge, fieldErrors, useDebounce } from "@/components/ui";

function UserForm({ user, onClose, onSaved }) {
  const editing = !!user;
  const [form, setForm] = useState({ name: user?.name || "", email: user?.email || "", role: user?.role || "developer", password: "", is_active: user?.is_active ?? true });
  const [errors, setErrors] = useState({});
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  const submit = async (e) => {
    e.preventDefault();
    const errs = {};
    if (form.name.trim().length < 2) errs.name = "Name must be at least 2 characters";
    if (!/^\S+@\S+\.\S+$/.test(form.email)) errs.email = "Enter a valid email address";
    if ((!editing || form.password) && (form.password.length < 8 || !/[A-Za-z]/.test(form.password) || !/\d/.test(form.password))) errs.password = "At least 8 characters with a letter and a number";
    setErrors(errs);
    if (Object.keys(errs).length) return;
    setBusy(true); setError(null);
    try {
      const body = { name: form.name, email: form.email, role: form.role };
      if (form.password) body.password = form.password;
      if (editing) { body.is_active = form.is_active; await api(`/users/${user.id}`, { method: "PUT", body }); }
      else await api("/users", { method: "POST", body });
      onSaved();
    } catch (err) { setError(err); setErrors(fieldErrors(err)); setBusy(false); }
  };

  return (
    <Modal title={editing ? "Edit user" : "Register user"} onClose={onClose}>
      <form onSubmit={submit} noValidate>
        <ErrorMessage error={error} />
        <div className="grid form">
          <Field label="Full name" error={errors.name}><input value={form.name} onChange={set("name")} /></Field>
          <Field label="Email" error={errors.email}><input type="email" value={form.email} onChange={set("email")} /></Field>
          <Field label="Role">
            <select value={form.role} onChange={set("role")}>{Object.entries(ROLE_LABELS).map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select>
          </Field>
          <Field label={editing ? "New password (optional)" : "Password"} error={errors.password}><input type="password" value={form.password} onChange={set("password")} /></Field>
          {editing && (
            <label className="check span2"><input type="checkbox" checked={form.is_active} onChange={(e) => setForm({ ...form, is_active: e.target.checked })} /> Account active</label>
          )}
        </div>
        <div className="modal-actions">
          <button type="button" className="btn ghost" onClick={onClose}>Cancel</button>
          <button className="btn" disabled={busy}>{busy ? "Saving…" : "Save"}</button>
        </div>
      </form>
    </Modal>
  );
}

function UsersContent() {
  const { user: me } = useAuth();
  const [q, setQ] = useState("");
  const [role, setRole] = useState("");
  const [page, setPage] = useState(1);
  const dq = useDebounce(q);
  const { data, loading, error, reload } = useApi("/users", { q: dq, role, page, page_size: 10 });
  const [editing, setEditing] = useState(null); // null | {} (new) | user
  const [deleting, setDeleting] = useState(null);

  return (
    <>
      <PageHeader title="User management" subtitle="Register and manage accounts and roles">
        <button className="btn" onClick={() => setEditing({})}>Register user</button>
      </PageHeader>
      <div className="filters">
        <input placeholder="Search name or email…" value={q} onChange={(e) => { setQ(e.target.value); setPage(1); }} aria-label="Search users" />
        <select value={role} onChange={(e) => { setRole(e.target.value); setPage(1); }} aria-label="Filter by role">
          <option value="">All roles</option>
          {Object.entries(ROLE_LABELS).map(([v, l]) => <option key={v} value={v}>{l}</option>)}
        </select>
      </div>
      <ErrorMessage error={error} onRetry={reload} />
      {loading && !data ? <Loading /> : data && (data.items.length === 0 ? <EmptyState title="No users found">Try a different search.</EmptyState> : (
        <>
          <div className="table-wrap">
            <table>
              <thead><tr><th>Name</th><th>Email</th><th>Role</th><th>Status</th><th>Joined</th><th></th></tr></thead>
              <tbody>
                {data.items.map((u) => (
                  <tr key={u.id}>
                    <td className="title">{u.name}</td><td>{u.email}</td><td><RoleBadge role={u.role} /></td>
                    <td><Badge value={u.is_active ? "Completed" : "Critical"} label={u.is_active ? "Active" : "Inactive"} /></td>
                    <td>{fmtDate(u.created_at.slice(0, 10))}</td>
                    <td className="right">
                      <div className="row" style={{ justifyContent: "flex-end" }}>
                        <button className="btn sm ghost" onClick={() => setEditing(u)}>Edit</button>
                        {u.id !== me.id && <button className="btn sm ghost danger" onClick={() => setDeleting(u)}>Delete</button>}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <Pagination page={data.page} pages={data.pages} total={data.total} onChange={setPage} />
        </>
      ))}
      {editing && <UserForm user={editing.id ? editing : null} onClose={() => setEditing(null)} onSaved={() => { setEditing(null); reload(); }} />}
      {deleting && (
        <ConfirmDialog title="Delete user" message={`Delete ${deleting.name}? Users that already have projects, tasks or activity cannot be deleted — deactivate them instead.`}
          onConfirm={async () => { await api(`/users/${deleting.id}`, { method: "DELETE" }); reload(); }} onClose={() => setDeleting(null)} />
      )}
    </>
  );
}

export default function UsersPage() {
  return <RoleGate roles={["admin"]}><UsersContent /></RoleGate>;
}
