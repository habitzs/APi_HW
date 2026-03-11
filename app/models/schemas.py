"""
Pydantic schemas — request bodies, response shapes, and shared enums.
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Optional
from uuid import UUID, uuid4

from pydantic import BaseModel, Field, field_validator


# Enums


class Priority(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class TaskStatus(str, Enum):
    BACKLOG = "backlog"
    TODO = "todo"
    IN_PROGRESS = "in_progress"
    IN_REVIEW = "in_review"
    DONE = "done"
    CANCELLED = "cancelled"



# Comment


class CommentCreate(BaseModel):
    author: str = Field(..., min_length=1, max_length=100)
    body: str = Field(..., min_length=1, max_length=2000)


class CommentOut(CommentCreate):
    id: UUID
    task_id: UUID
    created_at: datetime



# Task


class TaskBase(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = Field(None, max_length=5000)
    priority: Priority = Priority.MEDIUM
    assignee: Optional[str] = Field(None, max_length=100)
    due_date: Optional[datetime] = None


class TaskCreate(TaskBase):
    project_id: UUID


class TaskUpdate(TaskBase):
    """Full replacement — all fields required (same as create minus project_id)."""
    pass


class TaskPatch(BaseModel):
    """Partial update — every field is optional."""
    title: Optional[str] = Field(None, min_length=1, max_length=200)
    description: Optional[str] = Field(None, max_length=5000)
    priority: Optional[Priority] = None
    assignee: Optional[str] = Field(None, max_length=100)
    due_date: Optional[datetime] = None


class TaskStatusPatch(BaseModel):
    status: TaskStatus

    @field_validator("status")
    @classmethod
    def status_must_be_valid_transition(cls, v: TaskStatus) -> TaskStatus:
        # Placeholder — real apps would check the previous status here.
        return v


class TaskOut(TaskBase):
    id: UUID
    project_id: UUID
    status: TaskStatus
    created_at: datetime
    updated_at: datetime
    comments: list[CommentOut] = []



# Project


class ProjectBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=150)
    description: Optional[str] = Field(None, max_length=2000)
    owner: str = Field(..., min_length=1, max_length=100)


class ProjectCreate(ProjectBase):
    pass


class ProjectUpdate(ProjectBase):
    """Full replacement."""
    pass


class ProjectOut(ProjectBase):
    id: UUID
    created_at: datetime
    updated_at: datetime
    task_count: int = 0



# Generic pagination wrapper


class Page(BaseModel):
    total: int
    page: int
    page_size: int
    items: list  # typed at the router level via response_model
