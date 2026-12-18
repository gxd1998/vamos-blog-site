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
    music_dir: str = "./data/music"
    novel_save_dir: str = "./data/novels"
    novel_cover_dir: str = "./data/novel-covers"

    # 和风天气
    qweather_api_key: str = ""
    qweather_base_url: str = "https://devapi.qweather.com"
    weather_cache_ttl: int = 1800

    # 聚合老黄历
    juhe_calendar_key: str = ""
    juhe_calendar_base_url: str = "https://v.juhe.cn"
    calendar_cache_ttl: int = 86400
    calendar_prefetch_enabled: bool = True
    calendar_prefetch_hour: int = 2
    calendar_prefetch_minute: int = 30
    calendar_prefetch_days: int = 30
    calendar_prefetch_max_per_run: int = 10

    # AI 天气总结
    ai_base_url: str = ""
    ai_api_key: str = ""
    ai_model: str = "deepseek-chat"

    # LskyPro 图床
    lsky_url: str = ""
    lsky_token: str = ""

    # 番茄小说下载器与追更
    novel_downloader_url: str = "http://127.0.0.1:18423"
    novel_downloader_password: str = ""
    novel_direct_search_url: str = "https://novel.snssdk.com/api/novel/channel/homepage/search/search/v1/"
    novel_auto_update_enabled: bool = True
    novel_auto_update_hour: int = 2
    novel_worker_enabled: bool = True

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

    @property
    def music_path(self) -> Path:
        p = Path(self.music_dir)
        for sub in ("audio", "lyric", "cover"):
            (p / sub).mkdir(parents=True, exist_ok=True)
        return p

    @property
    def novel_save_path(self) -> Path:
        p = Path(self.novel_save_dir)
        (p / "imports").mkdir(parents=True, exist_ok=True)
        return p

    @property
    def novel_cover_path(self) -> Path:
        p = Path(self.novel_cover_dir)
        p.mkdir(parents=True, exist_ok=True)
        return p


@lru_cache
def get_settings() -> Settings:
    return Settings()
