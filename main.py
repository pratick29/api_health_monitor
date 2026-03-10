from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
import time

from app.core.config import get_settings
from app.core.logging import logger
from app.core.database import init_db
from app.scheduler.jobs import start_scheduler, stop_scheduler
from app.routes import endpoints, status, incidents, analytics
from app.routes.checks import router as checks_router

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    logger.info(f"Starting {settings.APP_NAME} v{settings.APP_VERSION}...")
    init_db()
    start_scheduler()
    logger.info("Application ready.")
    yield
    # Shutdown
    logger.info("Shutting down...")
    stop_scheduler()
    logger.info("Goodbye.")


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "A backend service that periodically monitors registered API endpoints, "
        "tracks uptime, response times, and raises incidents when things go wrong."
    ),
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)


# ── Middleware ─────────────────────────────────────────────────────────────────

@app.middleware("http")
async def log_requests(request: Request, call_next):
    start = time.monotonic()
    response = await call_next(request)
    duration_ms = (time.monotonic() - start) * 1000
    logger.debug(
        f"{request.method} {request.url.path} → {response.status_code} ({duration_ms:.1f}ms)"
    )
    return response


# ── Global error handler ───────────────────────────────────────────────────────

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled exception on {request.method} {request.url.path}: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"detail": "An internal server error occurred. Please try again later."},
    )


# ── Routers ────────────────────────────────────────────────────────────────────

app.include_router(endpoints.router, prefix="/api/v1")
app.include_router(status.router,    prefix="/api/v1")
app.include_router(incidents.router, prefix="/api/v1")
app.include_router(analytics.router, prefix="/api/v1")
app.include_router(checks_router,    prefix="/api/v1")


# ── Root ───────────────────────────────────────────────────────────────────────

@app.get("/", tags=["Root"], summary="API root / health ping")
def root():
    return {
        "service": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "running",
        "docs": "/docs",
    }


@app.get("/health", tags=["Root"], summary="Liveness check")
def health():
    return {"status": "ok"}
