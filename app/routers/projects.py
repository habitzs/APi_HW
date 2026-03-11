"""
Project endpoints
  GET  /projects          – paginated list of projects
  POST /projects          – create a new project
  PUT  /projects/{id}     – full replacement of a project
"""

from uuid import UUID

from fastapi import APIRouter, Query, status
from fastapi.responses import JSONResponse

from app.models.schemas import ProjectCreate, ProjectOut, ProjectUpdate
from app.services import create_project, list_projects, replace_project

router = APIRouter(prefix="/projects", tags=["Projects"])


@router.get(
    "",
    response_model=dict,
    summary="List all projects (paginated)",
)
def get_projects(
    page: int = Query(1, ge=1, description="1-based page number"),
    page_size: int = Query(10, ge=1, le=100, description="Items per page"),
):
    """
    Returns a paginated list of every project.

    - **page**: which page to return (starts at 1)
    - **page_size**: how many projects per page (max 100)
    """
    total, items = list_projects(page, page_size)
    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "items": [i.model_dump(mode="json") for i in items],
    }


@router.post(
    "",
    response_model=ProjectOut,
    status_code=status.HTTP_201_CREATED,
    summary="Create a project",
)
def post_project(body: ProjectCreate):
    """
    Creates a new project.

    - **name**: unique display name
    - **description**: optional long description
    - **owner**: username of the project owner
    """
    return create_project(body)


@router.put(
    "/{project_id}",
    response_model=ProjectOut,
    summary="Full-replace a project",
)
def put_project(project_id: UUID, body: ProjectUpdate):
    """
    Completely replaces the project record (all fields are overwritten).
    Use PATCH if you only want to update a subset of fields.
    """
    return replace_project(project_id, body)
