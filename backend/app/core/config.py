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

    APP_NAME: str = "Digital Detective"
    APP_ENV: str = "development"
    DEBUG: bool = False
    DEMO_MODE: bool = True
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    SECRET_KEY: str = "digital-detective-dev-secret-change-in-production-32chars"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440

    DATABASE_URL: str = f"sqlite:///{(BASE_DIR / 'digital_detective.db').as_posix()}"

    UPLOAD_DIR: str = str(BASE_DIR / "uploads")
    MAX_UPLOAD_SIZE_MB: int = 15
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

    def integration_status(self) -> dict[str, dict[str, bool | str]]:
        return {
            "openai": {
                "configured": bool(self.OPENAI_API_KEY),
                "label": "OpenAI GPT & Vision",
                "mode": "live" if self.OPENAI_API_KEY else ("demo" if self.DEMO_MODE else "unavailable"),
            },
            "reverse_image_search": {
                "configured": bool(self.SERPAPI_API_KEY or self.BING_VISUAL_SEARCH_KEY),
                "label": "Reverse Image Search (SerpApi / Bing)",
                "mode": "live"
                if (self.SERPAPI_API_KEY or self.BING_VISUAL_SEARCH_KEY)
                else ("demo" if self.DEMO_MODE else "unavailable"),
            },
            "image_ai_detection": {
                "configured": bool(
                    (self.SIGHTENGINE_API_USER and self.SIGHTENGINE_API_SECRET)
                    or self.HIVE_API_KEY
                    or self.OPENAI_API_KEY
                ),
                "label": "Image AI Detection (Sightengine / Hive / Vision)",
                "mode": "live"
                if (
                    (self.SIGHTENGINE_API_USER and self.SIGHTENGINE_API_SECRET)
                    or self.HIVE_API_KEY
                    or self.OPENAI_API_KEY
                )
                else ("demo" if self.DEMO_MODE else "unavailable"),
            },
            "text_ai_detection": {
                "configured": bool(self.GPTZERO_API_KEY or self.SAPLING_API_KEY or self.OPENAI_API_KEY),
                "label": "Text AI Detection (GPTZero / Sapling / OpenAI)",
                "mode": "live"
                if (self.GPTZERO_API_KEY or self.SAPLING_API_KEY or self.OPENAI_API_KEY)
                else ("demo" if self.DEMO_MODE else "unavailable"),
            },
            "web_search": {
                "configured": bool(self.TAVILY_API_KEY or self.SERPER_API_KEY),
                "label": "OSINT Source Search (Tavily / Serper)",
                "mode": "live"
                if (self.TAVILY_API_KEY or self.SERPER_API_KEY)
                else ("demo" if self.DEMO_MODE else "unavailable"),
            },
            "geolocation": {
                "configured": bool(self.OPENAI_API_KEY or self.OPENCAGE_API_KEY or self.ENABLE_NOMINATIM_GEOCODING),
                "label": "Geolocation & Geocoding (Vision / OSM / OpenCage)",
                "mode": "live"
                if (self.OPENAI_API_KEY or self.OPENCAGE_API_KEY)
                else ("demo" if self.DEMO_MODE else "unavailable"),
            },
        }


@lru_cache
def get_settings() -> Settings:
    return Settings()
