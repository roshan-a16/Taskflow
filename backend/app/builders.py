"""Turn Mongo documents into response schemas. Related users/projects are fetched in ONE batched query (no N+1)."""
from app.db import db
from app.models import TaskStatus, User
from app.schemas import ActivityOut, CommentOut, ProjectOut, TaskOut


def brief(u: dict | User) -> dict:
    if isinstance(u, User):
        return {"id": u.id, "name": u.name, "email": u.email, "role": u.role}
    return {"id": u["_id"], "name": u["name"], "email": u["email"], "role": u["role"]}


def users_map(ids) -> dict:
    ids = [i for i in set(ids) if i is not None]
    return {u["_id"]: u for u in db.users.find({"_id": {"$in": ids}})} if ids else {}


def projects_out(docs: list[dict]) -> list[ProjectOut]:
    ids = [d["_id"] for d in docs]
    uids = set()
    for d in docs:
        uids.add(d.get("manager_id"))
        uids.update(d.get("developer_ids", []))
    umap = users_map(uids)
    counts: dict[int, list[int]] = {}
    if ids:
        for r in db.tasks.aggregate([
            {"$match": {"project_id": {"$in": ids}}},
            {"$group": {"_id": {"p": "$project_id", "s": "$status"}, "n": {"$sum": 1}}},
        ]):
            c = counts.setdefault(r["_id"]["p"], [0, 0])
            c[0] += r["n"]
            if r["_id"]["s"] == TaskStatus.completed.value:
                c[1] += r["n"]
    out = []
    for d in docs:
        total, done = counts.get(d["_id"], (0, 0))
        out.append(ProjectOut.model_validate({
            **d, "id": d["_id"],
            "manager": brief(umap[d["manager_id"]]) if d.get("manager_id") in umap else None,
            "developers": [brief(umap[i]) for i in d.get("developer_ids", []) if i in umap],
            "task_count": total, "completed_count": done,
        }))
    return out


def tasks_out(docs: list[dict]) -> list[TaskOut]:
    pmap = {p["_id"]: p for p in db.projects.find({"_id": {"$in": list({d["project_id"] for d in docs})}})} if docs else {}
    umap = users_map([x for d in docs for x in (d.get("assignee_id"), d.get("created_by_id"))])
    return [
        TaskOut.model_validate({
            **d, "id": d["_id"],
            "project": {"id": d["project_id"], "name": pmap[d["project_id"]]["name"] if d["project_id"] in pmap else "(deleted)"},
            "assignee": brief(umap[d["assignee_id"]]) if d.get("assignee_id") in umap else None,
            "created_by": brief(umap[d["created_by_id"]]) if d.get("created_by_id") in umap else None,
        })
        for d in docs
    ]


def comments_out(docs: list[dict]) -> list[CommentOut]:
    umap = users_map([d["user_id"] for d in docs])
    return [CommentOut.model_validate({**d, "id": d["_id"], "user": brief(umap[d["user_id"]])}) for d in docs]


def activity_out(docs: list[dict]) -> list[ActivityOut]:
    umap = users_map([d["user_id"] for d in docs])
    tids = list({d["task_id"] for d in docs})
    tmap = {t["_id"]: t for t in db.tasks.find({"_id": {"$in": tids}})} if tids else {}
    return [
        ActivityOut.model_validate({
            **d, "id": d["_id"], "user": brief(umap[d["user_id"]]),
            "task": {"id": d["task_id"], "title": tmap[d["task_id"]]["title"] if d["task_id"] in tmap else ""},
        })
        for d in docs
    ]
