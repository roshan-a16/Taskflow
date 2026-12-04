"use client";
import { useEffect, useState } from "react";
import { ROLE_LABELS } from "@/lib/format";

export const Spinner = () => <div className="spinner" role="status" aria-label="Loading" />;
export const Loading = ({ text = "Loading…" }) => (
  <div className="loading"><Spinner /> <span>{text}</span></div>
);
export const ErrorMessage = ({ error, onRetry }) =>
  error ? (
    <div className="alert" role="alert">
      {typeof error === "string" ? error : error.message}
      {onRetry && <> <button className="btn sm ghost" onClick={onRetry}>Retry</button></>}
    </div>
  ) : null;
export const EmptyState = ({ title = "Nothing here yet", children }) => (
  <div className="empty"><strong>{title}</strong>{children}</div>
);
export const PageHeader = ({ title, subtitle, children }) => (
  <div className="page-head">
    <div><h1>{title}</h1>{subtitle && <p>{subtitle}</p>}</div>
    <div className="row">{children}</div>
  </div>
);
const cls = (v) => String(v).replace(/\s/g, "");
export const Badge = ({ value, label }) => <span className={`badge b-${cls(value)}`}>{label || value}</span>;
export const RoleBadge = ({ role }) => <Badge value={role} label={ROLE_LABELS[role] || role} />;
export const StatCard = ({ label, value, tone = "" }) => (
  <div className={`stat ${tone}`}><div className="label">{label}</div><div className="value">{value}</div></div>
);
export const Progress = ({ value }) => <div className="progress" title={`${value}%`}><div style={{ width: `${value}%` }} /></div>;

export function Field({ label, error, children }) {
  return (
    <div className="field">
      <label>{label}</label>
      {children}
      {error && <span className="err">{error}</span>}
    </div>
  );
}

export function Modal({ title, onClose, children }) {
  useEffect(() => {
    const onKey = (e) => e.key === "Escape" && onClose();
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);
  return (
    <div className="overlay" onMouseDown={(e) => e.target === e.currentTarget && onClose()}>
      <div className="modal" role="dialog" aria-modal="true" aria-label={title}>
        <div className="modal-head"><h2>{title}</h2><button className="x" onClick={onClose} aria-label="Close">×</button></div>
        {children}
      </div>
    </div>
  );
}

export function ConfirmDialog({ title, message, confirmLabel = "Delete", onConfirm, onClose }) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);
  const run = async () => {
    setBusy(true);
    try { await onConfirm(); onClose(); } catch (e) { setError(e); setBusy(false); }
  };
  return (
    <Modal title={title} onClose={onClose}>
      <ErrorMessage error={error} />
      <p>{message}</p>
      <div className="modal-actions">
        <button className="btn ghost" onClick={onClose}>Cancel</button>
        <button className="btn danger" onClick={run} disabled={busy}>{busy ? "Working…" : confirmLabel}</button>
      </div>
    </Modal>
  );
}

export function Pagination({ page, pages, total, onChange }) {
  if (!total) return null;
  return (
    <div className="pager">
      <span className="muted small">{total} result{total === 1 ? "" : "s"} · page {page} of {pages}</span>
      <div className="row">
        <button className="btn sm ghost" disabled={page <= 1} onClick={() => onChange(page - 1)}>Previous</button>
        <button className="btn sm ghost" disabled={page >= pages} onClick={() => onChange(page + 1)}>Next</button>
      </div>
    </div>
  );
}

export function useDebounce(value, delay = 350) {
  const [v, setV] = useState(value);
  useEffect(() => {
    const t = setTimeout(() => setV(value), delay);
    return () => clearTimeout(t);
  }, [value, delay]);
  return v;
}

/** Maps API 422 errors ({field,message}) to a { field: message } object for forms. */
export const fieldErrors = (err) => Object.fromEntries((err?.errors || []).filter((e) => e.field).map((e) => [e.field, e.message]));
