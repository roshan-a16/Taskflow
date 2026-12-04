"use client";
import { BarChart, DonutChart } from "@/components/Charts";
import { CoreStats, PRIORITY_COLORS, STATUS_COLORS, Upcoming } from "./shared";

export default function ManagerDashboard({ d }) {
  return (
    <div className="grid">
      <CoreStats d={d} />
      <div className="grid two">
        <div className="card"><h2>Task status across my projects</h2><DonutChart data={d.by_status} colors={STATUS_COLORS} /></div>
        <div className="card"><h2>Tasks by priority</h2><BarChart data={d.by_priority} color="#d49a2a" /></div>
        <div className="card"><h2>Progress by project</h2><BarChart stacked data={d.by_project.map((p) => ({ label: p.name, total: p.total, completed: p.completed }))} /></div>
        <div className="card"><h2>Developer workload (completed / assigned)</h2><BarChart stacked data={d.by_developer.map((p) => ({ label: `${p.name}${p.overdue ? ` · ${p.overdue} overdue` : ""}`, total: p.assigned, completed: p.completed }))} /></div>
      </div>
      <Upcoming tasks={d.upcoming} />
    </div>
  );
}
