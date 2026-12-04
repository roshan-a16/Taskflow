"""Dashboard analytics. Every number is aggregated from live MongoDB documents."""
from datetime import date

from fastapi import APIRouter, Depends

from app.access import task_scope
from app.builders import tasks_out, users_map
from app.db import db
from app.deps import require_roles
from app.models import Priority, Role, TaskStatus, User
from app.schemas import DashboardOut, DeveloperStat, LabelValue, ProjectStat

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])
DONE = TaskStatus.completed.value


def _group(match: dict, *keys: str) -> list[dict]:
    """COUNT(*) GROUP BY keys, computed inside MongoDB."""
    return list(db.tasks.aggregate([
        {"$match": match},
        {"$group": {"_id": {k: f"${k}" for k in keys}, "n": {"$sum": 1}}},
    ]))


def build_dashboard(user: User) -> DashboardOut:
    scope = task_scope(user)
    overdue_match = {"$and": [scope, {"due_date": {"$lt": date.today().isoformat()}, "status": {"$ne": DONE}}]}

    status_counts = {r["_id"]["status"]: r["n"] for r in _group(scope, "status")}
    prio_counts = {r["_id"]["priority"]: r["n"] for r in _group(scope, "priority")}
    total = sum(status_counts.values())
    completed = status_counts.get(DONE, 0)
    overdue = db.tasks.count_documents(overdue_match)

    if user.role == Role.admin:
        total_projects = db.projects.count_documents({})
    elif user.role == Role.project_manager:
        total_projects = db.projects.count_documents({"manager_id": user.id})
    else:
        total_projects = db.projects.count_documents({"developer_ids": user.id})

    per_project: dict[int, list[int]] = {}
    for r in _group(scope, "project_id", "status"):
        c = per_project.setdefault(r["_id"]["project_id"], [0, 0])
        c[0] += r["n"]
        c[1] += r["n"] if r["_id"]["status"] == DONE else 0
    names = {p["_id"]: p["name"] for p in db.projects.find({"_id": {"$in": list(per_project)}})} if per_project else {}
    by_project = [ProjectStat(name=names.get(pid, "?"), total=t, completed=c)
                  for pid, (t, c) in sorted(per_project.items(), key=lambda kv: -kv[1][0])[:8]]

    by_developer: list[DeveloperStat] = []
    if user.role != Role.developer:
        per_dev: dict[int, list[int]] = {}
        for r in _group({"$and": [scope, {"assignee_id": {"$ne": None}}]}, "assignee_id", "status"):
            c = per_dev.setdefault(r["_id"]["assignee_id"], [0, 0, 0])
            c[0] += r["n"]
            c[1] += r["n"] if r["_id"]["status"] == DONE else 0
        for r in _group(overdue_match, "assignee_id"):
            if r["_id"]["assignee_id"] in per_dev:
                per_dev[r["_id"]["assignee_id"]][2] = r["n"]
        umap = users_map(per_dev)
        by_developer = [DeveloperStat(name=umap[i]["name"], assigned=a, completed=c, overdue=o)
                        for i, (a, c, o) in sorted(per_dev.items(), key=lambda kv: -kv[1][0])[:10] if i in umap]

    upcoming_docs = list(db.tasks.find({"$and": [scope, {"status": {"$ne": DONE}}]}).sort([("due_date", 1), ("_id", 1)]).limit(5))

    return DashboardOut(
        role=user.role, total_projects=total_projects, total_tasks=total,
        pending=status_counts.get("Pending", 0), in_progress=status_counts.get("In Progress", 0),
        in_review=status_counts.get("In Review", 0), completed=completed, overdue=overdue,
        completion_percentage=round(100 * completed / total, 1) if total else 0.0,
        total_users=db.users.count_documents({}) if user.role == Role.admin else None,
        by_status=[LabelValue(label=s.value, value=status_counts.get(s.value, 0)) for s in TaskStatus],
        by_priority=[LabelValue(label=p.value, value=prio_counts.get(p.value, 0)) for p in Priority],
        by_project=by_project, by_developer=by_developer, upcoming=tasks_out(upcoming_docs),
    )


@router.get("/admin", response_model=DashboardOut, summary="Admin dashboard (all projects and tasks)")
def admin_dashboard(user: User = Depends(require_roles(Role.admin))):
    return build_dashboard(user)


@router.get("/project-manager", response_model=DashboardOut, summary="Project manager dashboard (own projects)")
def manager_dashboard(user: User = Depends(require_roles(Role.project_manager))):
    return build_dashboard(user)


@router.get("/developer", response_model=DashboardOut, summary="Developer dashboard (personal statistics)")
def developer_dashboard(user: User = Depends(require_roles(Role.developer))):
    return build_dashboard(user)
