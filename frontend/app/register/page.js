"use client";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { useAuth } from "@/lib/auth";
import { ErrorMessage, Field, fieldErrors } from "@/components/ui";

export default function RegisterPage() {
  const { register } = useAuth();
  const router = useRouter();
  const [form, setForm] = useState({ name: "", email: "", password: "", confirm: "" });
  const [errors, setErrors] = useState({});
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  const submit = async (e) => {
    e.preventDefault();
    const errs = {};
    if (form.name.trim().length < 2) errs.name = "Name must be at least 2 characters";
    if (!/^\S+@\S+\.\S+$/.test(form.email)) errs.email = "Enter a valid email address";
    if (form.password.length < 8 || !/[A-Za-z]/.test(form.password) || !/\d/.test(form.password)) errs.password = "At least 8 characters with a letter and a number";
    if (form.confirm !== form.password) errs.confirm = "Passwords do not match";
    setErrors(errs);
    if (Object.keys(errs).length) return;
    setBusy(true); setError(null);
    try { await register({ name: form.name, email: form.email, password: form.password }); router.replace("/dashboard"); }
    catch (err) { setError(err); setErrors(fieldErrors(err)); setBusy(false); }
  };

  return (
    <div className="auth">
      <div className="auth-card">
        <div className="brand" style={{ color: "var(--ink)", padding: 0 }}><span className="brand-mark" style={{ color: "#fff" }}>T</span> TaskFlow</div>
        <h1>Create account</h1>
        <p className="muted" style={{ margin: 0 }}>New accounts start as developers. An admin can change roles.</p>
        <form onSubmit={submit} noValidate>
          <ErrorMessage error={error} />
          <Field label="Full name" error={errors.name}><input value={form.name} onChange={set("name")} className={errors.name ? "invalid" : ""} /></Field>
          <Field label="Email" error={errors.email}><input type="email" value={form.email} onChange={set("email")} className={errors.email ? "invalid" : ""} /></Field>
          <Field label="Password" error={errors.password}><input type="password" value={form.password} onChange={set("password")} className={errors.password ? "invalid" : ""} /></Field>
          <Field label="Confirm password" error={errors.confirm}><input type="password" value={form.confirm} onChange={set("confirm")} className={errors.confirm ? "invalid" : ""} /></Field>
          <button className="btn" disabled={busy}>{busy ? "Creating…" : "Register"}</button>
        </form>
        <p className="small">Already registered? <Link href="/login">Sign in</Link></p>
      </div>
    </div>
  );
}
