"use client";
import { EmptyState } from "@/components/ui";

const COLORS = ["#94a3a0", "#2f6fb5", "#d49a2a", "#1f8a52", "#b42318"];

export function DonutChart({ data, colors = COLORS, centerLabel }) {
  const total = data.reduce((s, d) => s + d.value, 0);
  if (!total) return <EmptyState title="No data yet" />;
  const r = 54, c = 2 * Math.PI * r;
  let offset = 0;
  return (
    <div className="donut-wrap">
      <svg width="150" height="150" viewBox="0 0 150 150" role="img" aria-label="Donut chart">
        <g transform="rotate(-90 75 75)">
          {data.map((d, i) => {
            const len = (d.value / total) * c;
            const el = <circle key={d.label} cx="75" cy="75" r={r} fill="none" stroke={colors[i % colors.length]} strokeWidth="22" strokeDasharray={`${len} ${c - len}`} strokeDashoffset={-offset} />;
            offset += len;
            return el;
          })}
        </g>
        <text x="75" y="73" textAnchor="middle" fontSize="22" fontWeight="700" fill="#14201d">{total}</text>
        <text x="75" y="92" textAnchor="middle" fontSize="11" fill="#5d6b67">{centerLabel || "tasks"}</text>
      </svg>
      <div className="legend">
        {data.map((d, i) => (
          <div key={d.label}><span className="dot" style={{ background: colors[i % colors.length] }} />{d.label}: <strong>{d.value}</strong></div>
        ))}
      </div>
    </div>
  );
}

/** Horizontal bars. `data` = [{label, value}] or, with `stacked`, [{label, total, completed}]. */
export function BarChart({ data, color = "#0f6b5c", stacked = false }) {
  if (!data.length) return <EmptyState title="No data yet" />;
  const max = Math.max(...data.map((d) => (stacked ? d.total : d.value)), 1);
  return (
    <div className="hbars">
      {data.map((d) => (
        <div key={d.label}>
          <div className="hbar-label">
            <span>{d.label}</span>
            <strong>{stacked ? `${d.completed}/${d.total} done` : d.value}</strong>
          </div>
          <div className="hbar-track">
            {stacked ? (
              <>
                <div style={{ width: `${(d.completed / max) * 100}%`, background: "#1f8a52" }} />
                <div style={{ width: `${((d.total - d.completed) / max) * 100}%`, background: "#2f6fb5" }} />
              </>
            ) : (
              <div style={{ width: `${(d.value / max) * 100}%`, background: color }} />
            )}
          </div>
        </div>
      ))}
    </div>
  );
}
