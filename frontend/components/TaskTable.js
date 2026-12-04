"use client";
import Link from "next/link";
import { Badge } from "@/components/ui";
import { fmtDate } from "@/lib/format";

export default function TaskTable({ tasks, showProject = true }) {
  return (
    <div className="table-wrap">
      <table>
        <thead><tr><th>Task</th>{showProject && <th>Project</th>}<th>Assignee</th><th>Priority</th><th>Status</th><th>Due date</th></tr></thead>
        <tbody>
          {tasks.map((t) => (
            <tr key={t.id}>
              <td><Link href={`/tasks/${t.id}`} className="title">{t.title}</Link><div className="small muted">#{t.id}</div></td>
              {showProject && <td>{t.project.name}</td>}
              <td>{t.assignee?.name || <span className="muted">Unassigned</span>}</td>
              <td><Badge value={t.priority} /></td>
              <td><Badge value={t.status} /></td>
              <td>{fmtDate(t.due_date)} {t.is_overdue && <Badge value="overdue" label="Overdue" />}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
