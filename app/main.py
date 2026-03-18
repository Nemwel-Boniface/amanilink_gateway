"""This is the application entrypoint.

This file creates the FastAPI app, attaches middleware, includes routes,
and runs startup/shutdown tasks.
"""

import uuid
import uvicorn
from contextlib import asynccontextmanager
from typing import Callable

from fastapi import FastAPI, Request

from app.config import settings
from app.db.session import init_db
from app.routes import auth as auth_router
from app.services.auth_service import get_blacklist_manager
from app.utils.logging import logger


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Handles startup and shutdown events.
    Ensures Redis connections are opened and closed gracefully.
    """
    logger.info("Initializing AmaniLink Gateway services...", extra={"trace_id": "system-startup"})
    await init_db()
    bl = get_blacklist_manager()
    await bl.init()

    yield

    logger.info("Shutting down AmaniLink Gateway services...", extra={"trace_id": "system-shutdown"})
    await bl.close()


def create_app() -> FastAPI:
    """
    App Factory: Configures middleware, routes, and lifecycle management.
    """
    app = FastAPI(
        title=settings.PROJECT_NAME,
        debug=settings.DEBUG,
        lifespan=lifespan,
    )

    @app.middleware("http")
    async def add_process_time_and_trace_id(request: Request, call_next: Callable):
        trace_id = request.headers.get("X-Trace-Id") or str(uuid.uuid4())
        request.state.trace_id = trace_id

        response = await call_next(request)

        response.headers["X-Trace-Id"] = trace_id
        return response

    app.include_router(auth_router.router, prefix=settings.API_V1_STR)

    @app.get("/health", tags=["Health"])
    async def health_check():
        return {"status": "online", "version": settings.VERSION}

    return app


app = create_app()


if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.DEBUG,
    )