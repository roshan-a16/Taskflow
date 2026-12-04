export const ROLE_LABELS = { admin: "Admin", project_manager: "Project Manager", developer: "Developer" };
export const TASK_STATUSES = ["Pending", "In Progress", "In Review", "Completed"];
export const PRIORITIES = ["Low", "Medium", "High", "Critical"];
export const PROJECT_STATUSES = ["Planning", "Active", "On Hold", "Completed"];

export const fmtDate = (d) =>
  d ? new Date(`${d}T00:00:00`).toLocaleDateString("en-GB", { day: "2-digit", month: "short", year: "numeric" }) : "-";

// The API returns UTC timestamps; SQLite may omit the "Z".
export const fmtDateTime = (s) => {
  if (!s) return "-";
  const d = new Date(/[zZ]|[+-]\d\d:\d\d$/.test(s) ? s : `${s}Z`);
  return d.toLocaleString("en-GB", { day: "2-digit", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit" });
};

export const todayISO = () => new Date().toISOString().slice(0, 10);
export const roleHome = () => "/dashboard";
