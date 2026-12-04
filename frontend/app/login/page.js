"use client";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { useAuth } from "@/lib/auth";
import { ErrorMessage, Field } from "@/components/ui";

export default function LoginPage() {
  const { user, login } = useAuth();
  const router = useRouter();
  const [form, setForm] = useState({ email: "", password: "" });
  const [errors, setErrors] = useState({});
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => { if (user) router.replace("/dashboard"); }, [user, router]);

  const submit = async (e) => {
    e.preventDefault();
    const errs = {};
    if (!/^\S+@\S+\.\S+$/.test(form.email)) errs.email = "Enter a valid email address";
    if (!form.password) errs.password = "Password is required";
    setErrors(errs);
    if (Object.keys(errs).length) return;
    setBusy(true); setError(null);
    try { await login(form.email, form.password); router.replace("/dashboard"); }
    catch (err) { setError(err); setBusy(false); }
  };

  return (
    <div className="auth">
      <div className="auth-card">
        <div className="brand" style={{ color: "var(--ink)", padding: 0 }}><span className="brand-mark" style={{ color: "#fff" }}>T</span> TaskFlow</div>
        <h1>Sign in</h1>
        <p className="muted" style={{ margin: 0 }}>Manage projects, tasks and your team.</p>
        <form onSubmit={submit} noValidate>
          <ErrorMessage error={error} />
          <Field label="Email" error={errors.email}>
            <input type="email" autoComplete="email" value={form.email} className={errors.email ? "invalid" : ""} onChange={(e) => setForm({ ...form, email: e.target.value })} />
          </Field>
          <Field label="Password" error={errors.password}>
            <input type="password" autoComplete="current-password" value={form.password} className={errors.password ? "invalid" : ""} onChange={(e) => setForm({ ...form, password: e.target.value })} />
          </Field>
          <button className="btn" disabled={busy}>{busy ? "Signing in…" : "Sign in"}</button>
        </form>
        <p className="small">New here? <Link href="/register">Create an account</Link></p>
        <div className="demo">
          <strong>Demo accounts</strong><br />
          admin@taskflow.com / Admin@123<br />
          pm@taskflow.com / Password123<br />
          dev@taskflow.com / Password123
        </div>
      </div>
    </div>
  );
}
