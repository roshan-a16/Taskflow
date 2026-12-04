from fastapi import APIRouter, Depends, status

from app.access import get_task_for_user, task_scope
from app.builders import activity_out, brief, comments_out
from app.db import db, insert, utcnow
from app.deps import PageParams, get_current_user
from app.models import User
from app.pagination import page_of, paginate
from app.schemas import ActivityOut, CommentIn, CommentOut, Page

router = APIRouter(tags=["Comments & Activity"])


@router.get("/tasks/{task_id}/comments", response_model=Page[CommentOut])
def list_comments(task_id: int, params: PageParams = Depends(), user: User = Depends(get_current_user)):
    get_task_for_user(task_id, user)
    docs, total = paginate("comments", {"task_id": task_id}, params, [("created_at", 1), ("_id", 1)])
    return page_of(comments_out(docs), total, params)


@router.post("/tasks/{task_id}/comments", response_model=CommentOut, status_code=status.HTTP_201_CREATED)
def add_comment(task_id: int, data: CommentIn, user: User = Depends(get_current_user)):
    """The assigned developer, the project's manager and admins may comment."""
    get_task_for_user(task_id, user)
    doc = insert("comments", {"task_id": task_id, "user_id": user.id, "content": data.content, "created_at": utcnow()})
    return CommentOut.model_validate({**doc, "id": doc["_id"], "user": brief(user)})


@router.get("/tasks/{task_id}/activity", response_model=Page[ActivityOut])
def task_activity(task_id: int, params: PageParams = Depends(), user: User = Depends(get_current_user)):
    get_task_for_user(task_id, user)
    docs, total = paginate("activity_logs", {"task_id": task_id}, params, [("created_at", -1), ("_id", -1)])
    return page_of(activity_out(docs), total, params)


@router.get("/activity", response_model=Page[ActivityOut], summary="Recent activity across the tasks you can access")
def recent_activity(params: PageParams = Depends(), user: User = Depends(get_current_user)):
    scope = task_scope(user)
    flt = {"task_id": {"$in": db.tasks.distinct("_id", scope)}} if scope else {}
    docs, total = paginate("activity_logs", flt, params, [("created_at", -1), ("_id", -1)])
    return page_of(activity_out(docs), total, params)
