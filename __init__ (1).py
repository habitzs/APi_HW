"""
In-memory "database" + service layer.

In a real application this layer would talk to PostgreSQL / SQLAlchemy etc.
Keeping everything here makes it easy to swap without touching the routers.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional
from uuid import UUID, uuid4

from fastapi import HTTPException, status

from app.models.schemas import (
    CommentCreate,
    CommentOut,
    Priority,
    ProjectCreate,
    ProjectOut,
    ProjectUpdate,
    TaskCreate,
    TaskOut,
    TaskPatch,
    TaskStatus,
    TaskUpdate,
)


def _now() -> datetime:
    return datetime.now(timezone.utc)


#storage

_projects: dict[UUID, dict] = {}
_tasks: dict[UUID, dict] = {}
_comments: dict[UUID, dict] = {}  # keyed by comment id


# helpers

def _project_or_404(project_id: UUID) -> dict:
    p = _projects.get(project_id)
    if not p:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=f"Project {project_id} not found")
    return p


def _task_or_404(task_id: UUID) -> dict:
    t = _tasks.get(task_id)
    if not t:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=f"Task {task_id} not found")
    return t


def _comment_or_404(task_id: UUID, comment_id: UUID) -> dict:
    c = _comments.get(comment_id)
    if not c or c["task_id"] != task_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=f"Comment {comment_id} not found on task {task_id}")
    return c


def _task_to_out(t: dict) -> TaskOut:
    task_comments = [
        CommentOut(**c) for c in _comments.values() if c["task_id"] == t["id"]
    ]
    return TaskOut(**{**t, "comments": task_comments})


def _project_to_out(p: dict) -> ProjectOut:
    task_count = sum(1 for t in _tasks.values() if t["project_id"] == p["id"])
    return ProjectOut(**{**p, "task_count": task_count})


#proj service

def list_projects(page: int, page_size: int) -> tuple[int, list[ProjectOut]]:
    all_items = [_project_to_out(p) for p in _projects.values()]
    total = len(all_items)
    start = (page - 1) * page_size
    return total, all_items[start: start + page_size]


def create_project(data: ProjectCreate) -> ProjectOut:
    now = _now()
    record = {
        "id": uuid4(),
        "name": data.name,
        "description": data.description,
        "owner": data.owner,
        "created_at": now,
        "updated_at": now,
    }
    _projects[record["id"]] = record
    return _project_to_out(record)


def replace_project(project_id: UUID, data: ProjectUpdate) -> ProjectOut:
    record = _project_or_404(project_id)
    record.update(
        name=data.name,
        description=data.description,
        owner=data.owner,
        updated_at=_now(),
    )
    return _project_to_out(record)


#task service

def get_task(task_id: UUID) -> TaskOut:
    return _task_to_out(_task_or_404(task_id))


def create_task(data: TaskCreate) -> TaskOut:
    _project_or_404(data.project_id)  # FK check
    now = _now()
    record = {
        "id": uuid4(),
        "project_id": data.project_id,
        "title": data.title,
        "description": data.description,
        "priority": data.priority,
        "assignee": data.assignee,
        "due_date": data.due_date,
        "status": TaskStatus.BACKLOG,
        "created_at": now,
        "updated_at": now,
    }
    _tasks[record["id"]] = record
    return _task_to_out(record)


def replace_task(task_id: UUID, data: TaskUpdate) -> TaskOut:
    record = _task_or_404(task_id)
    record.update(
        title=data.title,
        description=data.description,
        priority=data.priority,
        assignee=data.assignee,
        due_date=data.due_date,
        updated_at=_now(),
    )
    return _task_to_out(record)


def patch_task(task_id: UUID, data: TaskPatch) -> TaskOut:
    record = _task_or_404(task_id)
    updates = data.model_dump(exclude_unset=True)
    record.update(**updates, updated_at=_now())
    return _task_to_out(record)


def transition_task_status(task_id: UUID, new_status: TaskStatus) -> TaskOut:
    record = _task_or_404(task_id)
    record["status"] = new_status
    record["updated_at"] = _now()
    return _task_to_out(record)


def delete_task(task_id: UUID) -> None:
    _task_or_404(task_id)
    # Cascade-delete comments
    orphans = [cid for cid, c in _comments.items() if c["task_id"] == task_id]
    for cid in orphans:
        del _comments[cid]
    del _tasks[task_id]


#comment

def add_comment(task_id: UUID, data: CommentCreate) -> CommentOut:
    _task_or_404(task_id)
    now = _now()
    record = {
        "id": uuid4(),
        "task_id": task_id,
        "author": data.author,
        "body": data.body,
        "created_at": now,
    }
    _comments[record["id"]] = record
    return CommentOut(**record)


def delete_comment(task_id: UUID, comment_id: UUID) -> None:
    _comment_or_404(task_id, comment_id)
    del _comments[comment_id]


#seed date

def seed() -> None:
    if _projects:
        return  # already seeded

    p1 = create_project(ProjectCreate(name="Alpha Launch", description="Q1 product launch", owner="alice"))
    p2 = create_project(ProjectCreate(name="Backend Revamp", description="Migrate to async stack", owner="bob"))

    t1 = create_task(TaskCreate(
        project_id=p1.id, title="Design landing page",
        description="Create Figma mockups", priority=Priority.HIGH, assignee="carol",
    ))
    t2 = create_task(TaskCreate(
        project_id=p1.id, title="Set up CI/CD pipeline",
        description="GitHub Actions → staging", priority=Priority.CRITICAL, assignee="dave",
    ))
    t3 = create_task(TaskCreate(
        project_id=p2.id, title="Replace sync DB calls",
        description="Swap psycopg2 for asyncpg", priority=Priority.HIGH, assignee="eve",
    ))

    transition_task_status(t2.id, TaskStatus.IN_PROGRESS)
    add_comment(t1.id, CommentCreate(author="alice", body="Make sure it matches brand guidelines."))
    add_comment(t1.id, CommentCreate(author="carol", body="Will send a draft by Friday."))
    add_comment(t3.id, CommentCreate(author="bob", body="Don't forget to update connection pooling config."))
