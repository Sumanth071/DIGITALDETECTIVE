from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import inspect, text

from app.api import routes_analyze, routes_auth, routes_investigations, routes_reports
from app.core.config import get_settings
from app.core.database import Base, engine
import app.models  # noqa: F401


def _ensure_schema_columns() -> None:
    """Safely add newly introduced columns on existing local databases."""
    inspector = inspect(engine)
    if "final_reports" in inspector.get_table_names():
        cols = {c["name"] for c in inspector.get_columns("final_reports")}
        if "plain_english_summary" not in cols:
            with engine.begin() as conn:
                conn.execute(text("ALTER TABLE final_reports ADD COLUMN plain_english_summary JSON"))


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings = get_settings()
    Path(settings.UPLOAD_DIR).mkdir(parents=True, exist_ok=True)
    Base.metadata.create_all(bind=engine)
    _ensure_schema_columns()
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.PROJECT_FULL_TITLE,
        description=settings.PROJECT_FULL_TITLE,
        version="2.0.0",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(routes_auth.router)
    app.include_router(routes_analyze.router)
    app.include_router(routes_investigations.router)
    app.include_router(routes_reports.router)

    @app.get("/api/health", tags=["System"])
    def health():
        return {
            "status": "ok",
            "app": settings.APP_NAME,
            "full_title": settings.PROJECT_FULL_TITLE,
            "demo_mode_enabled": settings.DEMO_MODE,
            "max_upload_size_mb": settings.MAX_UPLOAD_SIZE_MB,
            "max_media_upload_size_mb": settings.MAX_MEDIA_UPLOAD_SIZE_MB,
            "data_retention_days": settings.DATA_RETENTION_DAYS,
            "integrations": settings.integration_status(),
        }

    return app


app = create_app()
