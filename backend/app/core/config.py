from functools import lru_cache
from pathlib import Path
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parents[2]
ROOT_ENV = BASE_DIR.parent / ".env"
LOCAL_ENV = BASE_DIR / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=[str(ROOT_ENV), str(LOCAL_ENV)],
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "GeoTraceAI"
    PROJECT_FULL_TITLE: str = (
        "GeoTraceAI: An Intelligent AI System Using OSINT Tools for Image Geolocation and Deepfake Detection"
    )
    APP_ENV: str = "development"
    DEBUG: bool = False
    DEMO_MODE: bool = True
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    SECRET_KEY: str = "geotraceai-dev-secret-change-in-production-32chars"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440

    DATABASE_URL: str = f"sqlite:///{(BASE_DIR / 'digital_detective.db').as_posix()}"

    UPLOAD_DIR: str = str(BASE_DIR / "uploads")
    MAX_UPLOAD_SIZE_MB: int = 15
    MAX_MEDIA_UPLOAD_SIZE_MB: int = 50
    DATA_RETENTION_DAYS: int = 30

    RATE_LIMIT_REQUESTS_PER_MINUTE: int = 120
    RATE_LIMIT_ANALYSES_PER_MINUTE: int = 20

    # AI APIs
    OPENAI_API_KEY: str = ""
    OPENAI_TEXT_MODEL: str = "gpt-4o-mini"
    OPENAI_VISION_MODEL: str = "gpt-4o-mini"

    SIGHTENGINE_API_USER: str = ""
    SIGHTENGINE_API_SECRET: str = ""
    HIVE_API_KEY: str = ""

    GPTZERO_API_KEY: str = ""
    SAPLING_API_KEY: str = ""

    # OSINT & Geo APIs
    SERPAPI_API_KEY: str = ""
    BING_VISUAL_SEARCH_KEY: str = ""
    TAVILY_API_KEY: str = ""
    SERPER_API_KEY: str = ""
    OPENCAGE_API_KEY: str = ""
    ENABLE_NOMINATIM_GEOCODING: bool = True

    @property
    def cors_origins_list(self) -> List[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    @property
    def max_upload_bytes(self) -> int:
        return self.MAX_UPLOAD_SIZE_MB * 1024 * 1024

    @property
    def max_media_upload_bytes(self) -> int:
        return self.MAX_MEDIA_UPLOAD_SIZE_MB * 1024 * 1024

    def integration_status(self) -> dict[str, dict[str, bool | str]]:
        return {
            "local_pixel_ela_forensics": {
                "configured": True,
                "label": "Local Pixel, ELA & Metadata Forensics",
                "mode": "live",
            },
            "local_av_forensics": {
                "configured": True,
                "label": "Video & Audio Container/Signal Forensics",
                "mode": "live",
            },
            "local_stylometry_osint": {
                "configured": True,
                "label": "Linguistic Stylometry & Context Consistency",
                "mode": "live",
            },
            "openai": {
                "configured": bool(self.OPENAI_API_KEY),
                "label": "OpenAI GPT, Vision & Whisper",
                "mode": "live" if self.OPENAI_API_KEY else "local_fallback",
            },
            "reverse_image_search": {
                "configured": bool(self.SERPAPI_API_KEY or self.BING_VISUAL_SEARCH_KEY),
                "label": "Reverse Image Search (Bing / SerpApi / OSINT)",
                "mode": "live"
                if (self.SERPAPI_API_KEY or self.BING_VISUAL_SEARCH_KEY)
                else "osint_local",
            },
            "image_ai_detection": {
                "configured": bool(
                    (self.SIGHTENGINE_API_USER and self.SIGHTENGINE_API_SECRET)
                    or self.HIVE_API_KEY
                    or self.OPENAI_API_KEY
                ),
                "label": "Deepfake & AI Image Detection",
                "mode": "live"
                if (
                    (self.SIGHTENGINE_API_USER and self.SIGHTENGINE_API_SECRET)
                    or self.HIVE_API_KEY
                    or self.OPENAI_API_KEY
                )
                else "local_forensics",
            },
            "text_ai_detection": {
                "configured": bool(self.GPTZERO_API_KEY or self.SAPLING_API_KEY or self.OPENAI_API_KEY),
                "label": "AI Text & Stylometry Detection",
                "mode": "live"
                if (self.GPTZERO_API_KEY or self.SAPLING_API_KEY or self.OPENAI_API_KEY)
                else "local_stylometry",
            },
            "web_search": {
                "configured": bool(self.TAVILY_API_KEY or self.SERPER_API_KEY),
                "label": "OSINT Web & Wikipedia Fact Verification",
                "mode": "live"
                if (self.TAVILY_API_KEY or self.SERPER_API_KEY)
                else "osint_public",
            },
            "geolocation": {
                "configured": bool(self.OPENAI_API_KEY or self.OPENCAGE_API_KEY or self.ENABLE_NOMINATIM_GEOCODING),
                "label": "Geolocation & Geocoding (EXIF / OSM / Vision)",
                "mode": "live",
            },
        }


@lru_cache
def get_settings() -> Settings:
    return Settings()
