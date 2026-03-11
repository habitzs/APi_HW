from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.routers import projects, tasks
from app.services import seed


def create_app() -> FastAPI:
    app = FastAPI(title="Task & Project Management API", version="1.0.0")

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception):
        return JSONResponse(
            status_code=500,
            content={"detail": "An unexpected error occurred.", "type": type(exc).__name__},
        )

    app.include_router(projects.router)
    app.include_router(tasks.router)

    @app.get("/health", tags=["Meta"])
    def health():
        return {"status": "ok"}

    @app.on_event("startup")
    def on_startup():
        seed()

    return app


app = create_app()
