"""MongoDB connection, helpers, indexes and JSON-schema validation rules."""
import re
from datetime import datetime, timezone

from pymongo import ASCENDING, DESCENDING, MongoClient, ReturnDocument

from app.config import settings

IS_MOCK = settings.MONGODB_URL.startswith("mongomock://")  # used by the automated tests only


def _make_client():
    if IS_MOCK:
        import mongomock

        return mongomock.MongoClient(tz_aware=True)
    return MongoClient(settings.MONGODB_URL, tz_aware=True, serverSelectionTimeoutMS=5000)


client = _make_client()
db = client[settings.MONGODB_DB]

COLLECTIONS = ["users", "projects", "tasks", "comments", "activity_logs", "counters"]


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def next_id(name: str) -> int:
    """Auto-increment integer ids (keeps URLs like /tasks/12 and the frontend unchanged)."""
    doc = db.counters.find_one_and_update({"_id": name}, {"$inc": {"seq": 1}}, upsert=True, return_document=ReturnDocument.AFTER)
    return doc["seq"]


def insert(collection: str, data: dict) -> dict:
    doc = {"_id": next_id(collection), **data}
    db[collection].insert_one(doc)
    return doc


def fix(doc: dict | None) -> dict | None:
    """Expose the Mongo `_id` as `id` for the Pydantic schemas."""
    return None if doc is None else {**doc, "id": doc["_id"]}


def icontains(text: str) -> dict:
    return {"$regex": re.escape(text.strip()), "$options": "i"}


def ensure_indexes() -> None:
    db.users.create_index("email", unique=True)
    db.users.create_index("role")
    db.projects.create_index("manager_id")
    db.projects.create_index("status")
    db.projects.create_index("name")
    db.projects.create_index("developer_ids")  # multikey index: "projects of this developer"
    db.tasks.create_index([("project_id", ASCENDING), ("status", ASCENDING)])
    db.tasks.create_index([("assignee_id", ASCENDING), ("status", ASCENDING)])
    db.tasks.create_index("due_date")
    db.tasks.create_index("priority")
    db.tasks.create_index("title")
    db.comments.create_index([("task_id", ASCENDING), ("created_at", ASCENDING)])
    db.activity_logs.create_index([("task_id", ASCENDING), ("created_at", DESCENDING)])
    db.activity_logs.create_index("user_id")


_INT = ["int", "long"]
VALIDATORS = {
    "users": {"required": ["name", "email", "password_hash", "role", "is_active", "created_at"], "properties": {
        "name": {"bsonType": "string"}, "email": {"bsonType": "string"},
        "role": {"enum": ["admin", "project_manager", "developer"]}, "is_active": {"bsonType": "bool"}}},
    "projects": {"required": ["name", "status", "start_date", "end_date", "developer_ids"], "properties": {
        "name": {"bsonType": "string"}, "status": {"enum": ["Planning", "Active", "On Hold", "Completed"]},
        "manager_id": {"bsonType": ["int", "long", "null"]}, "developer_ids": {"bsonType": "array", "items": {"bsonType": _INT}}}},
    "tasks": {"required": ["title", "project_id", "priority", "status", "start_date", "due_date"], "properties": {
        "title": {"bsonType": "string"}, "project_id": {"bsonType": _INT},
        "priority": {"enum": ["Low", "Medium", "High", "Critical"]},
        "status": {"enum": ["Pending", "In Progress", "In Review", "Completed"]}}},
    "comments": {"required": ["task_id", "user_id", "content", "created_at"]},
    "activity_logs": {"required": ["task_id", "user_id", "action", "created_at"]},
}


def apply_validators() -> None:
    """Server-side validation rules ($jsonSchema). Skipped for the in-memory test database."""
    if IS_MOCK:
        return
    existing = set(db.list_collection_names())
    for name, schema in VALIDATORS.items():
        validator = {"$jsonSchema": {"bsonType": "object", **schema}}
        if name in existing:
            db.command("collMod", name, validator=validator, validationLevel="moderate")
        else:
            db.create_collection(name, validator=validator)
