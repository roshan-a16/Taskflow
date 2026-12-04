"use client";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { useAuth } from "@/lib/auth";
import { ROLE_LABELS } from "@/lib/format";
import { Loading } from "@/components/ui";

/** Protected layout: redirects to /login when there is no authenticated user. */
export default function Shell({ children }) {
  const { user, loading, logout } = useAuth();
  const router = useRouter();
  const pathname = usePathname();
  const [open, setOpen] = useState(false);

  useEffect(() => { if (!loading && !user) router.replace("/login"); }, [loading, user, router]);
  useEffect(() => setOpen(false), [pathname]);

  if (loading || !user) return <Loading text="Checking your session…" />;

  const nav = [
    ["/dashboard", "Dashboard"],
    ["/projects", "Projects"],
    ["/tasks", user.role === "developer" ? "My Tasks" : "Tasks"],
    ...(user.role === "admin" ? [["/users", "User Management"]] : []),
    ["/profile", "Profile"],
  ];
  const active = (href) => pathname === href || pathname.startsWith(href + "/");

  return (
    <div className="shell">
      <div className="topbar">
        <strong>TaskFlow</strong>
        <button onClick={() => setOpen(!open)} aria-label="Toggle menu" aria-expanded={open}>☰</button>
      </div>
      <aside className={`sidebar ${open ? "open" : ""}`}>
        <div className="brand"><span className="brand-mark">T</span> TaskFlow</div>
        <nav className="nav">
          {nav.map(([href, label]) => (
            <Link key={href} href={href} className={active(href) ? "active" : ""}>{label}</Link>
          ))}
        </nav>
        <div className="side-foot">
          <strong>{user.name}</strong>
          <span>{ROLE_LABELS[user.role]}</span>
          <div style={{ marginTop: 10 }}>
            <button className="btn sm ghost" style={{ color: "#cfe0db", borderColor: "rgba(255,255,255,.3)" }} onClick={() => { logout(); router.replace("/login"); }}>
              Sign out
            </button>
          </div>
        </div>
      </aside>
      <main className="main">{children}</main>
    </div>
  );
}

/** Wrap a page that only some roles may open (the backend enforces the same rule). */
export function RoleGate({ roles, children }) {
  const { user } = useAuth();
  const router = useRouter();
  const allowed = user && roles.includes(user.role);
  useEffect(() => { if (user && !allowed) router.replace("/dashboard"); }, [user, allowed, router]);
  return allowed ? children : null;
}
