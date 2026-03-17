import uuid
import uvicorn
from contextlib import asynccontextmanager
from typing import Callable

from fastapi import FastAPI, Request
from amanilink_gateway.api.v1 import auth as auth_router
from amanilink_gateway.core.config import settings
from amanilink_gateway.services.auth_service import get_blacklist_manager
from amanilink_gateway.utils.logging import logger

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Handles startup and shutdown events.
    Ensures Redis connections are opened and closed gracefully.
    """
    # Startup Logic
    logger.info("Initializing AmaniLink Gateway services...", extra={"trace_id": "system-startup"})
    bl = get_blacklist_manager()
    await bl.init()
    
    yield
    
    # Shutdown Logic
    logger.info("Shutting down AmaniLink Gateway services...", extra={"trace_id": "system-shutdown"})
    await bl.close()

def create_app() -> FastAPI:
    """
    App Factory: Configures middleware, routes, and lifecycle management.
    """
    app = FastAPI(
        title=settings.PROJECT_NAME, 
        debug=settings.DEBUG,
        lifespan=lifespan
    )

    # Middleware: Observability & Traceability
    @app.middleware("http")
    async def add_process_time_and_trace_id(request: Request, call_next: Callable):
        # Generate or capture a trace ID for distributed request tracking
        trace_id = request.headers.get("X-Trace-Id") or str(uuid.uuid4())
        request.state.trace_id = trace_id
        
        # In a real production environment, you would use a ContextVar here 
        # to ensure the logger captures this ID automatically.
        
        response = await call_next(request)
        
        # Return the trace ID to the client for debugging support
        response.headers["X-Trace-Id"] = trace_id
        return response

    # Include Auth Router
    app.include_router(auth_router.router, prefix="/api/v1")

    @app.get("/health", tags=["Health"])
    async def health_check():
        return {"status": "online", "version": settings.VERSION}

    return app

app = create_app()

if __name__ == "__main__":
    # The gateway is ready for lift-off
    uvicorn.run(
        "amanilink_gateway.main:app", 
        host="0.0.0.0", 
        port=8000, 
        reload=settings.DEBUG
    )