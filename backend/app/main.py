from __future__ import annotations

from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app.config import get_settings
from app.db import init_db
from app.routers import admin_blog, admin_logs, auth, blog, calendar, chronicle, homelab, music, novel, themes, weather
from app.services.calendar_service import calendar_service
from app.services.novel_service import novel_service
from app.services.weather_service import weather_service

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logging.getLogger("httpx").setLevel(logging.WARNING)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    await init_db()
    novel_service.start_background_tasks()
    calendar_service.start_background_tasks()
    yield
    await novel_service.stop_background_tasks()
    await calendar_service.stop_background_tasks()
    await weather_service.close()
    await calendar_service.close()


settings = get_settings()
app = FastAPI(
    title="一方隅 · Vamos API",
    version="2.1.0",
    lifespan=lifespan,
    docs_url="/api/docs" if settings.app_env != "production" else None,
    redoc_url=None,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(HTTPException)
async def http_exception_handler(_request: Request, exc: HTTPException) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={"code": exc.status_code, "msg": str(exc.detail), "detail": str(exc.detail)},
    )


@app.middleware("http")
async def add_robots_header(request: Request, call_next):
    resp = await call_next(request)
    if request.url.path.startswith("/api/novel") or request.url.path.startswith("/api/admin"):
        resp.headers["X-Robots-Tag"] = "noindex, nofollow"
    return resp


app.include_router(auth.router)
app.include_router(blog.router)
app.include_router(admin_blog.router)
app.include_router(admin_logs.router)
app.include_router(weather.router)
app.include_router(calendar.router)
app.include_router(music.router)
app.include_router(novel.router)
app.include_router(themes.router)
app.include_router(chronicle.router)
app.include_router(homelab.router)

app.mount("/uploads", StaticFiles(directory=str(settings.upload_path)), name="uploads")
app.mount("/media/music", StaticFiles(directory=str(settings.music_path)), name="media-music")
app.mount(
    "/media/novel-covers",
    StaticFiles(directory=str(settings.novel_cover_path)),
    name="media-novel-covers",
)


@app.get("/api/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "service": "vamos-v2", "version": "2.1.0"}
