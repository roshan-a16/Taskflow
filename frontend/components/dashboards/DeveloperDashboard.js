"use client";
import { BarChart, DonutChart } from "@/components/Charts";
import { CoreStats, STATUS_COLORS, Upcoming } from "./shared";

export default function DeveloperDashboard({ d }) {
  return (
    <div className="grid">
      <CoreStats d={d} />
      <div className="grid two">
        <div className="card"><h2>My tasks by status</h2><DonutChart data={d.by_status} colors={STATUS_COLORS} /></div>
        <div className="card"><h2>My tasks by priority</h2><BarChart data={d.by_priority} color="#d49a2a" /></div>
        <div className="card"><h2>My progress by project</h2><BarChart stacked data={d.by_project.map((p) => ({ label: p.name, total: p.total, completed: p.completed }))} /></div>
      </div>
      <Upcoming tasks={d.upcoming} />
    </div>
  );
}
