from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import routes_analyze, routes_auth, routes_investigations, routes_reports
from app.core.config import get_settings
from app.core.database import Base, engine
import app.models  # noqa: F401


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings = get_settings()
    Path(settings.UPLOAD_DIR).mkdir(parents=True, exist_ok=True)
    Base.metadata.create_all(bind=engine)
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.APP_NAME,
        description="AI-Orchestrated Framework for Multimodal OSINT-Based Media Authenticity Verification",
        version="1.0.0",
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
            "demo_mode_enabled": settings.DEMO_MODE,
            "max_upload_size_mb": settings.MAX_UPLOAD_SIZE_MB,
            "data_retention_days": settings.DATA_RETENTION_DAYS,
            "integrations": settings.integration_status(),
        }

    return app


app = create_app()
