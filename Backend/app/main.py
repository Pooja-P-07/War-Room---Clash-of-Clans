"""FastAPI application entrypoint."""
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_router
from app.automation.scheduler import AutomationScheduler
from app.core.config import settings
from app.core.exceptions import register_exception_handlers
from app.core.logging import setup_logging
from app.database.session import init_db
from app.websocket.routes import ws_router

setup_logging(settings.DEBUG)


@asynccontextmanager
async def lifespan(_: FastAPI):
    Path(settings.UPLOAD_DIR).mkdir(parents=True, exist_ok=True)
    if settings.DATABASE_URL.startswith("sqlite"):
        init_db()  # dev convenience; PostgreSQL deployments use `alembic upgrade head`
    scheduler = AutomationScheduler(settings.AUTOMATION_INTERVAL_SECONDS)
    if settings.AUTOMATION_ENABLED:
        scheduler.start()
    try:
        yield
    finally:
        if scheduler.is_running:
            await scheduler.stop()


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "Backend for the Clash of Clans AI War Room. All AI outputs are labelled with their "
        "`source` (mock / rule_based / statistical / model) so mock results are never presented "
        "as real predictions."
    ),
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
register_exception_handlers(app)
app.include_router(api_router, prefix=settings.API_V1_PREFIX)
app.include_router(ws_router)


@app.get("/health", tags=["system"])
def health():
    return {"success": True, "data": {"status": "ok", "version": settings.APP_VERSION}}
