from __future__ import annotations
from datetime import datetime, timezone
from typing import Optional
from uuid import UUID, uuid4
from fastapi import HTTPException, status
from app.models.schemas import (
    CommentCreate, CommentOut, Priority,
    ProjectCreate, ProjectOut, ProjectUpdate,
    TaskCreate, TaskOut, TaskPatch, TaskStatus, TaskUpdate,
)

def _now(): return datetime.now(timezone.utc)

_projects: dict[UUID, dict] = {}
_tasks: dict[UUID, dict] = {}
_comments: dict[UUID, dict] = {}

def _project_or_404(project_id):
    p = _projects.get(project_id)
    if not p: raise HTTPException(status.HTTP_404_NOT_FOUND, detail=f"Project {project_id} not found")
    return p

def _task_or_404(task_id):
    t = _tasks.get(task_id)
    if not t: raise HTTPException(status.HTTP_404_NOT_FOUND, detail=f"Task {task_id} not found")
    return t

def _comment_or_404(task_id, comment_id):
    c = _comments.get(comment_id)
    if not c or c["task_id"] != task_id: raise HTTPException(status.HTTP_404_NOT_FOUND, detail=f"Comment {comment_id} not found")
    return c

def _task_to_out(t):
    task_comments = [CommentOut(**c) for c in _comments.values() if c["task_id"] == t["id"]]
    return TaskOut(**{**t, "comments": task_comments})

def _project_to_out(p):
    task_count = sum(1 for t in _tasks.values() if t["project_id"] == p["id"])
    return ProjectOut(**{**p, "task_count": task_count})

def list_projects(page, page_size):
    all_items = [_project_to_out(p) for p in _projects.values()]
    total = len(all_items)
    start = (page - 1) * page_size
    return total, all_items[start: start + page_size]

def create_project(data):
    now = _now()
    record = {"id": uuid4(), "name": data.name, "description": data.description, "owner": data.owner, "created_at": now, "updated_at": now}
    _projects[record["id"]] = record
    return _project_to_out(record)

def replace_project(project_id, data):
    record = _project_or_404(project_id)
    record.update(name=data.name, description=data.description, owner=data.owner, updated_at=_now())
    return _project_to_out(record)

def get_task(task_id):
    return _task_to_out(_task_or_404(task_id))

def create_task(data):
    _project_or_404(data.project_id)
    now = _now()
    record = {"id": uuid4(), "project_id": data.project_id, "title": data.title, "description": data.description, "priority": data.priority, "assignee": data.assignee, "due_date": data.due_date, "status": TaskStatus.BACKLOG, "created_at": now, "updated_at": now}
    _tasks[record["id"]] = record
    return _task_to_out(record)

def replace_task(task_id, data):
    record = _task_or_404(task_id)
    record.update(title=data.title, description=data.description, priority=data.priority, assignee=data.assignee, due_date=data.due_date, updated_at=_now())
    return _task_to_out(record)

def patch_task(task_id, data):
    record = _task_or_404(task_id)
    updates = data.model_dump(exclude_unset=True)
    record.update(**updates, updated_at=_now())
    return _task_to_out(record)

def transition_task_status(task_id, new_status):
    record = _task_or_404(task_id)
    record["status"] = new_status
    record["updated_at"] = _now()
    return _task_to_out(record)

def delete_task(task_id):
    _task_or_404(task_id)
    orphans = [cid for cid, c in _comments.items() if c["task_id"] == task_id]
    for cid in orphans: del _comments[cid]
    del _tasks[task_id]

def add_comment(task_id, data):
    _task_or_404(task_id)
    now = _now()
    record = {"id": uuid4(), "task_id": task_id, "author": data.author, "body": data.body, "created_at": now}
    _comments[record["id"]] = record
    return CommentOut(**record)

def delete_comment(task_id, comment_id):
    _comment_or_404(task_id, comment_id)
    del _comments[comment_id]

def seed():
    if _projects: return
    p1 = create_project(ProjectCreate(name="Alpha Launch", description="Q1 product launch", owner="alice"))
    p2 = create_project(ProjectCreate(name="Backend Revamp", description="Migrate to async stack", owner="bob"))
    t1 = create_task(TaskCreate(project_id=p1.id, title="Design landing page", description="Create Figma mockups", priority=Priority.HIGH, assignee="carol"))
    t2 = create_task(TaskCreate(project_id=p1.id, title="Set up CI/CD pipeline", description="GitHub Actions", priority=Priority.CRITICAL, assignee="dave"))
    t3 = create_task(TaskCreate(project_id=p2.id, title="Replace sync DB calls", description="Swap psycopg2 for asyncpg", priority=Priority.HIGH, assignee="eve"))
    transition_task_status(t2.id, TaskStatus.IN_PROGRESS)
    add_comment(t1.id, CommentCreate(author="alice", body="Match brand guidelines."))
    add_comment(t1.id, CommentCreate(author="carol", body="Draft by Friday."))
    add_comment(t3.id, CommentCreate(author="bob", body="Update connection pooling config."))
