"use client";
import { useState } from "react";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { ErrorMessage, Field, PageHeader, RoleBadge, fieldErrors } from "@/components/ui";
import { fmtDate } from "@/lib/format";

export default function ProfilePage() {
  const { user, setUser } = useAuth();
  const [form, setForm] = useState({ name: user.name, current_password: "", new_password: "" });
  const [errors, setErrors] = useState({});
  const [error, setError] = useState(null);
  const [ok, setOk] = useState(false);
  const [busy, setBusy] = useState(false);
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  const submit = async (e) => {
    e.preventDefault();
    const errs = {};
    if (form.name.trim().length < 2) errs.name = "Name must be at least 2 characters";
    if (form.new_password && (form.new_password.length < 8 || !/[A-Za-z]/.test(form.new_password) || !/\d/.test(form.new_password))) errs.new_password = "At least 8 characters with a letter and a number";
    if (form.new_password && !form.current_password) errs.current_password = "Enter your current password";
    setErrors(errs); setOk(false);
    if (Object.keys(errs).length) return;
    setBusy(true); setError(null);
    try {
      const body = { name: form.name };
      if (form.new_password) { body.current_password = form.current_password; body.new_password = form.new_password; }
      setUser(await api("/auth/me", { method: "PUT", body }));
      setForm({ ...form, current_password: "", new_password: "" });
      setOk(true);
    } catch (err) { setError(err); setErrors(fieldErrors(err)); }
    setBusy(false);
  };

  return (
    <>
      <PageHeader title="Profile" subtitle="Your account details" />
      <div className="grid two">
        <div className="card">
          <h2>Account</h2>
          <dl className="detail-grid" style={{ margin: 0 }}>
            <div><dt>Name</dt><dd>{user.name}</dd></div>
            <div><dt>Email</dt><dd>{user.email}</dd></div>
            <div><dt>Role</dt><dd><RoleBadge role={user.role} /></dd></div>
            <div><dt>Member since</dt><dd>{fmtDate(user.created_at?.slice(0, 10))}</dd></div>
          </dl>
        </div>
        <form className="card grid" onSubmit={submit} noValidate>
          <h2>Edit profile</h2>
          <ErrorMessage error={error} />
          {ok && <div className="alert ok">Profile updated.</div>}
          <Field label="Full name" error={errors.name}><input value={form.name} onChange={set("name")} /></Field>
          <Field label="Current password" error={errors.current_password}><input type="password" value={form.current_password} onChange={set("current_password")} /></Field>
          <Field label="New password (optional)" error={errors.new_password}><input type="password" value={form.new_password} onChange={set("new_password")} /></Field>
          <div><button className="btn" disabled={busy}>{busy ? "Saving…" : "Save changes"}</button></div>
        </form>
      </div>
    </>
  );
}
