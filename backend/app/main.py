from __future__ import annotations

from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app.config import get_settings
from app.db import init_db
from app.routers import admin_blog, auth, blog, calendar, weather
from app.services.calendar_service import calendar_service
from app.services.weather_service import weather_service

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    await init_db()
    yield
    await weather_service.close()
    await calendar_service.close()


settings = get_settings()
app = FastAPI(
    title="一方隅 · Vamos API",
    version="2.0.0",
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


app.include_router(auth.router)
app.include_router(blog.router)
app.include_router(admin_blog.router)
app.include_router(weather.router)
app.include_router(calendar.router)

app.mount("/uploads", StaticFiles(directory=str(settings.upload_path)), name="uploads")


@app.get("/api/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "service": "vamos-v2", "version": "2.0.0"}
