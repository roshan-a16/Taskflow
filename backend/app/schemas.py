"""Pydantic request/response schemas (validation of all inputs and outputs)."""
from datetime import date, datetime
from typing import Generic, TypeVar

from pydantic import BaseModel, ConfigDict, EmailStr, Field, computed_field, field_validator, model_validator

from app.models import Priority, ProjectStatus, Role, TaskStatus

T = TypeVar("T")


class ORM(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class Page(BaseModel, Generic[T]):
    items: list[T]
    total: int
    page: int
    page_size: int
    pages: int


def validate_password(v: str) -> str:
    if not any(c.isalpha() for c in v) or not any(c.isdigit() for c in v):
        raise ValueError("Password must contain at least one letter and one number")
    return v


Password = Field(min_length=8, max_length=64)


# ---------- Users / auth ----------
class UserBrief(ORM):
    id: int
    name: str
    email: EmailStr
    role: Role


class UserOut(UserBrief):
    is_active: bool
    created_at: datetime


class RegisterIn(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    password: str = Password

    _pw = field_validator("password")(validate_password)

    @field_validator("name")
    @classmethod
    def strip_name(cls, v: str) -> str:
        return v.strip()


class LoginIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class UserCreate(RegisterIn):
    role: Role = Role.developer


class UserUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=100)
    email: EmailStr | None = None
    role: Role | None = None
    is_active: bool | None = None
    password: str | None = Field(default=None, min_length=8, max_length=64)

    @field_validator("password")
    @classmethod
    def _pw(cls, v):
        return validate_password(v) if v is not None else v


class ProfileUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=100)
    current_password: str | None = None
    new_password: str | None = Field(default=None, min_length=8, max_length=64)

    @field_validator("new_password")
    @classmethod
    def _pw(cls, v):
        return validate_password(v) if v is not None else v

    @model_validator(mode="after")
    def need_current(self):
        if self.new_password and not self.current_password:
            raise ValueError("current_password is required to set a new password")
        return self


# ---------- Projects ----------
class ProjectBrief(ORM):
    id: int
    name: str


class ProjectBase(BaseModel):
    name: str = Field(min_length=2, max_length=150)
    description: str = Field(default="", max_length=5000)
    status: ProjectStatus = ProjectStatus.planning
    start_date: date
    end_date: date
    manager_id: int | None = None
    developer_ids: list[int] = []

    @model_validator(mode="after")
    def dates(self):
        if self.end_date < self.start_date:
            raise ValueError("end_date cannot be before start_date")
        return self


class ProjectCreate(ProjectBase):
    pass


class ProjectUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=150)
    description: str | None = Field(default=None, max_length=5000)
    status: ProjectStatus | None = None
    start_date: date | None = None
    end_date: date | None = None
    manager_id: int | None = None
    developer_ids: list[int] | None = None


class DevelopersUpdate(BaseModel):
    developer_ids: list[int]


class ProjectOut(ORM):
    id: int
    name: str
    description: str
    status: ProjectStatus
    start_date: date
    end_date: date
    manager: UserBrief | None = None
    developers: list[UserBrief] = []
    created_at: datetime
    updated_at: datetime
    task_count: int = 0
    completed_count: int = 0

    @computed_field
    @property
    def progress(self) -> int:
        return round(100 * self.completed_count / self.task_count) if self.task_count else 0


# ---------- Tasks ----------
class TaskBase(BaseModel):
    title: str = Field(min_length=2, max_length=200)
    description: str = Field(default="", max_length=5000)
    priority: Priority = Priority.medium
    assignee_id: int | None = None
    start_date: date | None = None
    due_date: date


class TaskCreate(TaskBase):
    project_id: int
    status: TaskStatus = TaskStatus.pending

    @model_validator(mode="after")
    def dates(self):
        if self.start_date and self.due_date < self.start_date:
            raise ValueError("due_date cannot be before start_date")
        return self


class TaskUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=2, max_length=200)
    description: str | None = Field(default=None, max_length=5000)
    priority: Priority | None = None
    status: TaskStatus | None = None
    assignee_id: int | None = None
    start_date: date | None = None
    due_date: date | None = None


class StatusUpdate(BaseModel):
    status: TaskStatus


class TaskOut(ORM):
    id: int
    title: str
    description: str
    project: ProjectBrief
    assignee: UserBrief | None = None
    created_by: UserBrief | None = None
    priority: Priority
    status: TaskStatus
    start_date: date
    due_date: date
    created_at: datetime
    updated_at: datetime

    @computed_field
    @property
    def is_overdue(self) -> bool:
        return self.status != TaskStatus.completed and self.due_date < date.today()


# ---------- Comments / activity ----------
class CommentIn(BaseModel):
    content: str = Field(min_length=1, max_length=2000)

    @field_validator("content")
    @classmethod
    def not_blank(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("Comment cannot be empty")
        return v


class CommentOut(ORM):
    id: int
    task_id: int
    user: UserBrief
    content: str
    created_at: datetime


class TaskRef(ORM):
    id: int
    title: str


class ActivityOut(ORM):
    id: int
    task: TaskRef
    user: UserBrief
    action: str
    details: str
    created_at: datetime


# ---------- Dashboard ----------
class LabelValue(BaseModel):
    label: str
    value: int


class ProjectStat(BaseModel):
    name: str
    total: int
    completed: int


class DeveloperStat(BaseModel):
    name: str
    assigned: int
    completed: int
    overdue: int


class DashboardOut(BaseModel):
    role: Role
    total_projects: int
    total_tasks: int
    pending: int
    in_progress: int
    in_review: int
    completed: int
    overdue: int
    completion_percentage: float
    total_users: int | None = None
    by_status: list[LabelValue]
    by_priority: list[LabelValue]
    by_project: list[ProjectStat]
    by_developer: list[DeveloperStat] = []
    upcoming: list[TaskOut]
