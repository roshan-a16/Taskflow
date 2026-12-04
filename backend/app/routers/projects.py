from datetime import date

from fastapi import APIRouter, Depends, Query, status

from app.access import can_manage_project, can_view_project, get_project_or_404
from app.builders import projects_out
from app.db import db, icontains, insert, utcnow
from app.deps import PageParams, get_current_user, require_roles
from app.exceptions import BadRequest, Forbidden
from app.models import ProjectStatus, Role, User
from app.pagination import page_of, paginate
from app.schemas import DevelopersUpdate, Page, ProjectCreate, ProjectOut, ProjectUpdate

router = APIRouter(prefix="/projects", tags=["Projects"])
admin_only = require_roles(Role.admin)


def _check_manager(manager_id: int) -> None:
    u = db.users.find_one({"_id": manager_id})
    if not u or u["role"] != Role.project_manager.value or not u["is_active"]:
        raise BadRequest("manager_id must be an active user with the project_manager role")


def _check_developers(ids: list[int]) -> list[int]:
    ids = sorted(set(ids))
    found = list(db.users.find({"_id": {"$in": ids}})) if ids else []
    if len(found) != len(ids) or any(d["role"] != Role.developer.value or not d["is_active"] for d in found):
        raise BadRequest("developer_ids must all be active users with the developer role")
    return ids


@router.get("", response_model=Page[ProjectOut])
def list_projects(
    q: str | None = Query(None, description="Search by project name"),
    status_: ProjectStatus | None = Query(None, alias="status"),
    manager_id: int | None = None,
    params: PageParams = Depends(),
    user: User = Depends(get_current_user),
):
    flt: dict = {}
    if user.role == Role.project_manager:
        flt["manager_id"] = user.id
    elif user.role == Role.developer:
        flt["developer_ids"] = user.id
    if q:
        flt["name"] = icontains(q)
    if status_:
        flt["status"] = status_.value
    if manager_id and user.role == Role.admin:
        flt["manager_id"] = manager_id
    docs, total = paginate("projects", flt, params, [("created_at", -1), ("_id", -1)])
    return page_of(projects_out(docs), total, params)


@router.post("", response_model=ProjectOut, status_code=status.HTTP_201_CREATED)
def create_project(data: ProjectCreate, _: User = Depends(admin_only)):
    if data.manager_id is not None:
        _check_manager(data.manager_id)
    now = utcnow()
    doc = insert("projects", {
        "name": data.name.strip(), "description": data.description, "status": data.status.value,
        "start_date": data.start_date.isoformat(), "end_date": data.end_date.isoformat(),
        "manager_id": data.manager_id, "developer_ids": _check_developers(data.developer_ids),
        "created_at": now, "updated_at": now,
    })
    return projects_out([doc])[0]


@router.get("/{project_id}", response_model=ProjectOut)
def get_project(project_id: int, user: User = Depends(get_current_user)):
    project = get_project_or_404(project_id)
    if not can_view_project(user, project):
        raise Forbidden("You do not have access to this project")
    return projects_out([project])[0]


@router.put("/{project_id}", response_model=ProjectOut)
def update_project(project_id: int, data: ProjectUpdate, _: User = Depends(admin_only)):
    project = get_project_or_404(project_id)
    fields = data.model_dump(exclude_unset=True)
    start = fields.get("start_date") or date.fromisoformat(project["start_date"])
    end = fields.get("end_date") or date.fromisoformat(project["end_date"])
    if end < start:
        raise BadRequest("end_date cannot be before start_date")
    changes: dict = {}
    for key in ("name", "description"):
        if fields.get(key) is not None:
            changes[key] = fields[key].strip() if key == "name" else fields[key]
    if fields.get("status") is not None:
        changes["status"] = fields["status"].value
    changes["start_date"], changes["end_date"] = start.isoformat(), end.isoformat()
    if "manager_id" in fields:
        if fields["manager_id"] is not None:
            _check_manager(fields["manager_id"])
        changes["manager_id"] = fields["manager_id"]
    if fields.get("developer_ids") is not None:
        changes["developer_ids"] = _check_developers(fields["developer_ids"])
    changes["updated_at"] = utcnow()
    db.projects.update_one({"_id": project_id}, {"$set": changes})
    return projects_out([get_project_or_404(project_id)])[0]


@router.put("/{project_id}/developers", response_model=ProjectOut, summary="Set the developers of a project (admin or its manager)")
def set_developers(project_id: int, data: DevelopersUpdate, user: User = Depends(get_current_user)):
    project = get_project_or_404(project_id)
    if not can_manage_project(user, project):
        raise Forbidden("Only an admin or the project manager can change project members")
    db.projects.update_one({"_id": project_id}, {"$set": {"developer_ids": _check_developers(data.developer_ids), "updated_at": utcnow()}})
    return projects_out([get_project_or_404(project_id)])[0]


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_project(project_id: int, _: User = Depends(admin_only)):
    get_project_or_404(project_id)
    task_ids = db.tasks.distinct("_id", {"project_id": project_id})  # cascade: tasks, comments, activity
    if task_ids:
        db.comments.delete_many({"task_id": {"$in": task_ids}})
        db.activity_logs.delete_many({"task_id": {"$in": task_ids}})
        db.tasks.delete_many({"_id": {"$in": task_ids}})
    db.projects.delete_one({"_id": project_id})
