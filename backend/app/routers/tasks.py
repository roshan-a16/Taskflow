from datetime import date

from fastapi import APIRouter, Depends, Query, status

from app.access import can_manage_project, get_project_or_404, get_task_for_user, task_scope
from app.builders import tasks_out
from app.db import db, icontains, insert, utcnow
from app.deps import PageParams, get_current_user
from app.exceptions import BadRequest, Forbidden
from app.models import Priority, Role, TaskStatus, User
from app.pagination import page_of, paginate
from app.schemas import Page, StatusUpdate, TaskCreate, TaskOut, TaskUpdate

router = APIRouter(prefix="/tasks", tags=["Tasks"])
DEV_ALLOWED = {TaskStatus.pending, TaskStatus.in_progress, TaskStatus.in_review}
DONE = TaskStatus.completed.value


def _log(task_id: int, user: User, action: str, details: str) -> None:
    insert("activity_logs", {"task_id": task_id, "user_id": user.id, "action": action, "details": details, "created_at": utcnow()})


def _check_assignee(project: dict, assignee_id: int | None) -> dict | None:
    if assignee_id is None:
        return None
    dev = db.users.find_one({"_id": assignee_id})
    if not dev or dev["role"] != Role.developer.value or not dev["is_active"]:
        raise BadRequest("Assignee must be an active developer")
    if assignee_id not in project.get("developer_ids", []):
        raise BadRequest("Assignee must be a developer assigned to this project")
    return dev


def _name(user_id: int | None) -> str:
    u = db.users.find_one({"_id": user_id}) if user_id else None
    return u["name"] if u else "Unassigned"


@router.get("", response_model=Page[TaskOut])
def list_tasks(
    q: str | None = Query(None, description="Search by title"),
    status_: TaskStatus | None = Query(None, alias="status"),
    priority: Priority | None = None,
    project_id: int | None = None,
    assignee_id: int | None = None,
    overdue: bool | None = Query(None, description="true = only overdue tasks"),
    sort_by: str = Query("due_date", pattern="^(due_date|created_at|updated_at|title)$"),
    order: str = Query("asc", pattern="^(asc|desc)$"),
    params: PageParams = Depends(),
    user: User = Depends(get_current_user),
):
    flt: dict = dict(task_scope(user))  # row-level scoping by role
    if q:
        flt["title"] = icontains(q)
    if status_:
        flt["status"] = status_.value
    if priority:
        flt["priority"] = priority.value
    extra: list[dict] = []  # AND-ed on top of the role scope, so filters can never widen access
    if project_id:
        extra.append({"project_id": project_id})
    if assignee_id:
        extra.append({"assignee_id": assignee_id})
    if overdue is True:
        extra.append({"due_date": {"$lt": date.today().isoformat()}, "status": {"$ne": DONE}})
    if extra:
        flt = {"$and": [flt, *extra]}
    docs, total = paginate("tasks", flt, params, [(sort_by, 1 if order == "asc" else -1), ("_id", -1)])
    return page_of(tasks_out(docs), total, params)


@router.post("", response_model=TaskOut, status_code=status.HTTP_201_CREATED)
def create_task(data: TaskCreate, user: User = Depends(get_current_user)):
    project = get_project_or_404(data.project_id)
    if not can_manage_project(user, project):
        raise Forbidden("Only an admin or the project manager can create tasks in this project")
    assignee = _check_assignee(project, data.assignee_id)
    start = data.start_date or date.today()
    if data.due_date < start:
        raise BadRequest("due_date cannot be before start_date")
    now = utcnow()
    task = insert("tasks", {
        "title": data.title.strip(), "description": data.description, "project_id": project["_id"],
        "assignee_id": assignee["_id"] if assignee else None, "created_by_id": user.id,
        "priority": data.priority.value, "status": data.status.value,
        "start_date": start.isoformat(), "due_date": data.due_date.isoformat(), "created_at": now, "updated_at": now,
    })
    _log(task["_id"], user, "created", "Task created" + (f" and assigned to {assignee['name']}" if assignee else ""))
    return tasks_out([task])[0]


@router.get("/{task_id}", response_model=TaskOut)
def get_task(task_id: int, user: User = Depends(get_current_user)):
    task, _ = get_task_for_user(task_id, user)
    return tasks_out([task])[0]


@router.put("/{task_id}", response_model=TaskOut, summary="Edit a task (admin / project manager of the project)")
def update_task(task_id: int, data: TaskUpdate, user: User = Depends(get_current_user)):
    task, project = get_task_for_user(task_id, user, manage=True)
    fields = data.model_dump(exclude_unset=True)
    start = fields.get("start_date") or date.fromisoformat(task["start_date"])
    due = fields.get("due_date") or date.fromisoformat(task["due_date"])
    if due < start:
        raise BadRequest("due_date cannot be before start_date")
    sets: dict = {}
    if "assignee_id" in fields and fields["assignee_id"] != task.get("assignee_id"):
        new = _check_assignee(project, fields["assignee_id"])
        sets["assignee_id"] = new["_id"] if new else None
        _log(task_id, user, "assignment_changed", f"Assignee changed from {_name(task.get('assignee_id'))} to {new['name'] if new else 'Unassigned'}")
    if fields.get("status") and fields["status"].value != task["status"]:
        _log(task_id, user, "status_changed", f"Status changed from {task['status']} to {fields['status'].value}")
        sets["status"] = fields["status"].value
    changed = []
    for key in ("title", "description", "priority", "start_date", "due_date"):
        if fields.get(key) is None:
            continue
        val = fields[key]
        val = val.value if hasattr(val, "value") else val.isoformat() if hasattr(val, "isoformat") else (val.strip() if key == "title" else val)
        if val != task[key]:
            sets[key] = val
            changed.append(key.replace("_", " "))
    if changed:
        _log(task_id, user, "updated", "Updated " + ", ".join(changed))
    if sets:
        sets["updated_at"] = utcnow()
        db.tasks.update_one({"_id": task_id}, {"$set": sets})
    return tasks_out([db.tasks.find_one({"_id": task_id})])[0]


@router.patch("/{task_id}/status", response_model=TaskOut, summary="Change status (developers: Pending / In Progress / In Review only)")
def change_status(task_id: int, data: StatusUpdate, user: User = Depends(get_current_user)):
    task, _ = get_task_for_user(task_id, user)
    if user.role == Role.developer:
        if data.status not in DEV_ALLOWED:
            raise Forbidden("Developers can submit work for review; only a manager can mark a task Completed")
        if task["status"] == DONE:
            raise Forbidden("This task is already completed and can only be reopened by a manager")
    if data.status.value != task["status"]:
        _log(task_id, user, "status_changed", f"Status changed from {task['status']} to {data.status.value}")
        db.tasks.update_one({"_id": task_id}, {"$set": {"status": data.status.value, "updated_at": utcnow()}})
        task = db.tasks.find_one({"_id": task_id})
    return tasks_out([task])[0]


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(task_id: int, user: User = Depends(get_current_user)):
    get_task_for_user(task_id, user, manage=True)
    db.comments.delete_many({"task_id": task_id})
    db.activity_logs.delete_many({"task_id": task_id})
    db.tasks.delete_one({"_id": task_id})
