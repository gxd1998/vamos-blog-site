from functools import lru_cache
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_env: str = "development"
    port: int = 8080
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    admin_password: str = "vamos123"
    jwt_secret: str = "vamos-dev-secret-change-in-production"
    jwt_expire_days: int = 30

    db_path: str = "./data/vamos.db"
    upload_dir: str = "./data/uploads"

    qweather_api_key: str = ""
    qweather_base_url: str = "https://devapi.qweather.com"
    weather_cache_ttl: int = 1800

    juhe_calendar_key: str = ""
    juhe_calendar_base_url: str = "https://v.juhe.cn"
    calendar_cache_ttl: int = 86400

    ai_base_url: str = ""
    ai_api_key: str = ""
    ai_model: str = "deepseek-chat"

    lsky_url: str = ""
    lsky_token: str = ""

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def db_file(self) -> Path:
        p = Path(self.db_path)
        p.parent.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def upload_path(self) -> Path:
        p = Path(self.upload_dir)
        p.mkdir(parents=True, exist_ok=True)
        return p


@lru_cache
def get_settings() -> Settings:
    return Settings()
