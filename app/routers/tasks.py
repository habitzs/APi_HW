"""
Task endpoints
  GET    /tasks/{id}                        – fetch a single task (+ its comments)
  POST   /tasks                             – create a task inside a project
  POST   /tasks/{id}/comments              – add a comment to a task
  PUT    /tasks/{id}                        – full replacement
  PATCH  /tasks/{id}                        – partial field update
  PATCH  /tasks/{id}/status                – status-only transition
  DELETE /tasks/{id}                        – delete task (cascades comments)
  DELETE /tasks/{id}/comments/{comment_id} – remove a single comment
"""

from uuid import UUID

from fastapi import APIRouter, status

from app.models.schemas import (
    CommentCreate,
    CommentOut,
    TaskCreate,
    TaskOut,
    TaskPatch,
    TaskStatusPatch,
    TaskUpdate,
)
from app.services import (
    add_comment,
    create_task,
    delete_comment,
    delete_task,
    get_task,
    patch_task,
    replace_task,
    transition_task_status,
)

router = APIRouter(prefix="/tasks", tags=["Tasks"])


# ── GET ────────────────────────────────────────────────────────────────────

@router.get(
    "/{task_id}",
    response_model=TaskOut,
    summary="Get a task by ID",
)
def get_task_endpoint(task_id: UUID):
    """
    Returns the full task record, including all attached comments, priority,
    assignee, status, and timestamps.
    """
    return get_task(task_id)


# ── POST ───────────────────────────────────────────────────────────────────

@router.post(
    "",
    response_model=TaskOut,
    status_code=status.HTTP_201_CREATED,
    summary="Create a task",
)
def post_task(body: TaskCreate):
    """
    Creates a new task inside an existing project.

    - **project_id**: must reference an existing project
    - **title**: short summary (max 200 chars)
    - **priority**: low | medium | high | critical (default: medium)
    - **assignee**: optional username
    - **due_date**: optional ISO-8601 datetime
    """
    return create_task(body)


@router.post(
    "/{task_id}/comments",
    response_model=CommentOut,
    status_code=status.HTTP_201_CREATED,
    summary="Add a comment to a task",
)
def post_comment(task_id: UUID, body: CommentCreate):
    """
    Appends a new comment to the specified task.

    - **author**: commenter's username
    - **body**: comment text (max 2000 chars)
    """
    return add_comment(task_id, body)


# ── PUT ────────────────────────────────────────────────────────────────────

@router.put(
    "/{task_id}",
    response_model=TaskOut,
    summary="Full-replace a task",
)
def put_task(task_id: UUID, body: TaskUpdate):
    """
    Completely replaces the task's mutable fields.  
    All body fields are **required** — omitting a field resets it to its default.
    Use PATCH `/tasks/{id}` for partial updates.
    """
    return replace_task(task_id, body)


# ── PATCH ──────────────────────────────────────────────────────────────────

@router.patch(
    "/{task_id}",
    response_model=TaskOut,
    summary="Partial-update a task",
)
def patch_task_endpoint(task_id: UUID, body: TaskPatch):
    """
    Updates only the fields present in the request body.  
    Any field omitted from the body is left unchanged.

    Updatable: `title`, `description`, `priority`, `assignee`, `due_date`
    """
    return patch_task(task_id, body)


@router.patch(
    "/{task_id}/status",
    response_model=TaskOut,
    summary="Transition task status",
)
def patch_task_status(task_id: UUID, body: TaskStatusPatch):
    """
    Changes **only** the task status without touching any other field.
    Valid statuses: `backlog` → `todo` → `in_progress` → `in_review` → `done` | `cancelled`
    """
    return transition_task_status(task_id, body.status)


# ── DELETE ─────────────────────────────────────────────────────────────────

@router.delete(
    "/{task_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a task",
)
def delete_task_endpoint(task_id: UUID):
    """
    Permanently deletes the task and **all** its comments.  
    This action is irreversible.
    """
    delete_task(task_id)


@router.delete(
    "/{task_id}/comments/{comment_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a comment",
)
def delete_comment_endpoint(task_id: UUID, comment_id: UUID):
    """
    Removes a single comment from a task.
    Returns 404 if the comment does not belong to the given task.
    """
    delete_comment(task_id, comment_id)
