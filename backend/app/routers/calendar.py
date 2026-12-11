from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Query

from app.services.calendar_service import calendar_service

router = APIRouter(prefix="/api/calendar", tags=["calendar"])


def _ok(data: Any) -> dict[str, Any]:
    return {"code": 200, "msg": "操作成功", "data": data}


@router.get("/daily")
async def calendar_daily(date: str | None = Query(None)) -> dict[str, Any]:
    return _ok(await calendar_service.get_daily(date))


@router.get("/hours")
async def calendar_hours(date: str | None = Query(None)) -> dict[str, Any]:
    return _ok(await calendar_service.get_hours(date))
