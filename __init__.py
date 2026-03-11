"""
Application factory
"""

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.routers import projects, tasks
from app.services import seed


def create_app() -> FastAPI:
    app = FastAPI(
        title="Task & Project Management API",
        description=(
            "A production-style REST API demonstrating all five HTTP methods.\n\n"
            "**Endpoints at a glance**\n\n"
            "| Method | Path | Purpose |\n"
            "|--------|------|---------|\n"
            "| GET | `/projects` | Paginated project list |\n"
            "| GET | `/tasks/{id}` | Fetch a single task |\n"
            "| POST | `/projects` | Create a project |\n"
            "| POST | `/tasks/{id}/comments` | Add a comment |\n"
            "| PUT | `/projects/{id}` | Full-replace a project |\n"
            "| PUT | `/tasks/{id}` | Full-replace a task |\n"
            "| PATCH | `/tasks/{id}` | Partial-update a task |\n"
            "| PATCH | `/tasks/{id}/status` | Transition task status |\n"
            "| DELETE | `/tasks/{id}` | Delete a task (cascade) |\n"
            "| DELETE | `/tasks/{id}/comments/{cid}` | Delete one comment |\n"
        ),
        version="1.0.0",
        contact={"name": "Platform Team", "email": "platform@example.com"},
        license_info={"name": "MIT"},
    )

    # ── CORS ───────────────────────────────────────────────────────────────
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # ── Global error handler ───────────────────────────────────────────────
    @app.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception):
        return JSONResponse(
            status_code=500,
            content={"detail": "An unexpected error occurred.", "type": type(exc).__name__},
        )

    # ── Routers ────────────────────────────────────────────────────────────
    app.include_router(projects.router)
    app.include_router(tasks.router)

    # ── Health-check ───────────────────────────────────────────────────────
    @app.get("/health", tags=["Meta"], summary="Health check")
    def health():
        """Returns 200 OK when the service is up."""
        return {"status": "ok"}

    # ── Seed on startup ────────────────────────────────────────────────────
    @app.on_event("startup")
    def on_startup():
        seed()

    return app


app = create_app()
