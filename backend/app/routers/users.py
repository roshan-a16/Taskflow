from fastapi import APIRouter, Depends, Query, status

from app.builders import brief
from app.db import db, fix, icontains, insert, utcnow
from app.deps import PageParams, require_roles
from app.exceptions import Conflict, NotFound
from app.models import Role, User
from app.pagination import page_of, paginate
from app.schemas import Page, UserBrief, UserCreate, UserOut, UserUpdate
from app.security import hash_password

router = APIRouter(prefix="/users", tags=["Users"])
admin_only = require_roles(Role.admin)


@router.get("/developers", response_model=list[UserBrief], summary="All active developers (admin / project manager)")
def list_developers(_: User = Depends(require_roles(Role.admin, Role.project_manager))):
    return [brief(u) for u in db.users.find({"role": "developer", "is_active": True}).sort("name", 1)]


@router.get("/managers", response_model=list[UserBrief], summary="All active project managers (admin)")
def list_managers(_: User = Depends(admin_only)):
    return [brief(u) for u in db.users.find({"role": "project_manager", "is_active": True}).sort("name", 1)]


@router.get("", response_model=Page[UserOut])
def list_users(
    q: str | None = Query(None, description="Search by name or email"),
    role: Role | None = None,
    params: PageParams = Depends(),
    _: User = Depends(admin_only),
):
    flt: dict = {}
    if q:
        flt["$or"] = [{"name": icontains(q)}, {"email": icontains(q)}]
    if role:
        flt["role"] = role.value
    docs, total = paginate("users", flt, params, [("created_at", -1), ("_id", -1)])
    return page_of([UserOut.model_validate(fix(d)) for d in docs], total, params)


@router.post("", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def create_user(data: UserCreate, _: User = Depends(admin_only)):
    email = data.email.lower()
    if db.users.find_one({"email": email}, {"_id": 1}):
        raise Conflict("An account with this email already exists")
    doc = insert("users", {"name": data.name, "email": email, "password_hash": hash_password(data.password),
                           "role": data.role.value, "is_active": True, "created_at": utcnow()})
    return UserOut.model_validate(fix(doc))


def _get(user_id: int) -> dict:
    doc = db.users.find_one({"_id": user_id})
    if not doc:
        raise NotFound("User")
    return doc


@router.get("/{user_id}", response_model=UserOut)
def get_user(user_id: int, _: User = Depends(admin_only)):
    return UserOut.model_validate(fix(_get(user_id)))


@router.put("/{user_id}", response_model=UserOut)
def update_user(user_id: int, data: UserUpdate, admin: User = Depends(admin_only)):
    doc = _get(user_id)
    changes: dict = {}
    if data.email and data.email.lower() != doc["email"]:
        if db.users.find_one({"email": data.email.lower()}, {"_id": 1}):
            raise Conflict("An account with this email already exists")
        changes["email"] = data.email.lower()
    if doc["_id"] == admin.id and (data.role not in (None, Role.admin) or data.is_active is False):
        raise Conflict("You cannot demote or deactivate your own account")
    if data.name:
        changes["name"] = data.name.strip()
    if data.role:
        changes["role"] = data.role.value
    if data.is_active is not None:
        changes["is_active"] = data.is_active
    if data.password:
        changes["password_hash"] = hash_password(data.password)
    if changes:
        db.users.update_one({"_id": user_id}, {"$set": changes})
    return UserOut.model_validate(fix(_get(user_id)))


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_user(user_id: int, admin: User = Depends(admin_only)):
    doc = _get(user_id)
    if doc["_id"] == admin.id:
        raise Conflict("You cannot delete your own account")
    related = (
        db.projects.count_documents({"manager_id": user_id})
        + db.tasks.count_documents({"$or": [{"assignee_id": user_id}, {"created_by_id": user_id}]})
        + db.comments.count_documents({"user_id": user_id})
        + db.activity_logs.count_documents({"user_id": user_id})
    )
    if related:
        raise Conflict("User has related projects/tasks/activity. Deactivate the account instead of deleting it.")
    db.projects.update_many({}, {"$pull": {"developer_ids": user_id}})
    db.users.delete_one({"_id": user_id})
