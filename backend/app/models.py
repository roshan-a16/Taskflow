"""Enums and the authenticated-user object. MongoDB collections: users, projects, tasks, comments, activity_logs."""
import enum
from dataclasses import dataclass
from datetime import datetime


class Role(str, enum.Enum):
    admin = "admin"
    project_manager = "project_manager"
    developer = "developer"


class ProjectStatus(str, enum.Enum):
    planning = "Planning"
    active = "Active"
    on_hold = "On Hold"
    completed = "Completed"


class TaskStatus(str, enum.Enum):
    pending = "Pending"
    in_progress = "In Progress"
    in_review = "In Review"
    completed = "Completed"


class Priority(str, enum.Enum):
    low = "Low"
    medium = "Medium"
    high = "High"
    critical = "Critical"


@dataclass
class User:
    id: int
    name: str
    email: str
    password_hash: str
    role: Role
    is_active: bool
    created_at: datetime

    @classmethod
    def from_doc(cls, d: dict) -> "User":
        return cls(d["_id"], d["name"], d["email"], d["password_hash"], Role(d["role"]), d["is_active"], d["created_at"])
