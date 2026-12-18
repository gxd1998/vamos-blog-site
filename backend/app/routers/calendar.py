from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Query

from app.deps import require_admin
from app.services.calendar_service import calendar_service

router = APIRouter(prefix="/api/calendar", tags=["calendar"])


def _ok(data: Any) -> dict[str, Any]:
    """保持与原 AjaxResult 完全兼容的返回包装（兼容安卓 App）。"""
    return {"code": 200, "msg": "操作成功", "data": data}


@router.get("/daily")
async def calendar_daily(date: str | None = Query(None)) -> dict[str, Any]:
    return _ok(await calendar_service.get_daily(date))


@router.get("/hours")
async def calendar_hours(date: str | None = Query(None)) -> dict[str, Any]:
    return _ok(await calendar_service.get_hours(date))


@router.get("/cache/stats")
async def calendar_cache_stats(_admin: dict = Depends(require_admin)) -> dict[str, Any]:
    return _ok(await calendar_service.get_cache_stats())


@router.post("/cache/prefetch")
async def calendar_cache_prefetch(
    days: int | None = Query(None, ge=1, le=365),
    max_per_run: int | None = Query(None, ge=1, le=100),
    _admin: dict = Depends(require_admin),
) -> dict[str, Any]:
    return _ok(await calendar_service.prefetch_upcoming(days=days, max_per_run=max_per_run))
