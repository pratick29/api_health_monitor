from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # App
    APP_NAME: str = "API Health Monitoring System"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False

    # Database
    DATABASE_URL: str = "postgresql://postgres:password@localhost:5432/api_health_monitor"

    # Monitoring
    CHECK_INTERVAL_SECONDS: int = 60
    RESPONSE_TIME_THRESHOLD_SECONDS: float = 2.0

    class Config:
        env_file = ".env"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    return Settings()
