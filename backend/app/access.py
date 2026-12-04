"""Object-level authorization rules (prevents ID-tampering / IDOR)."""
from app.db import db
from app.exceptions import Forbidden, NotFound
from app.models import Role, User


def task_scope(user: User) -> dict:
    """Mongo filter limiting which tasks a user may see."""
    if user.role == Role.admin:
        return {}
    if user.role == Role.project_manager:
        return {"project_id": {"$in": db.projects.distinct("_id", {"manager_id": user.id})}}
    return {"assignee_id": user.id}


def can_view_project(user: User, project: dict) -> bool:
    if user.role == Role.admin:
        return True
    if user.role == Role.project_manager:
        return project.get("manager_id") == user.id
    return user.id in project.get("developer_ids", [])


def can_manage_project(user: User, project: dict) -> bool:
    """Admin, or the project's own manager."""
    return user.role == Role.admin or (user.role == Role.project_manager and project.get("manager_id") == user.id)


def get_project_or_404(project_id: int) -> dict:
    project = db.projects.find_one({"_id": project_id})
    if not project:
        raise NotFound("Project")
    return project


def get_task_for_user(task_id: int, user: User, manage: bool = False) -> tuple[dict, dict]:
    """Returns (task, project) after verifying the user may access (or, with manage=True, modify) the task."""
    task = db.tasks.find_one({"_id": task_id})
    if not task:
        raise NotFound("Task")
    project = db.projects.find_one({"_id": task["project_id"]}) or {}
    if manage:
        if not can_manage_project(user, project):
            raise Forbidden("Only an admin or the project manager can modify this task")
    else:
        allowed = (
            user.role == Role.admin
            or (user.role == Role.project_manager and project.get("manager_id") == user.id)
            or (user.role == Role.developer and task.get("assignee_id") == user.id)
        )
        if not allowed:
            raise Forbidden("You do not have access to this task")
    return task, project
