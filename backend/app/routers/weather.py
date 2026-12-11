from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Query, Request

from app.deps import get_client_ip
from app.services.weather_service import weather_service

router = APIRouter(prefix="/api/weather", tags=["weather"])


def _ok(data: Any) -> dict[str, Any]:
    """保持与原 AjaxResult 完全兼容的返回包装（兼容安卓 App）。"""
    return {"code": 200, "msg": "操作成功", "data": data}


@router.get("/now")
async def weather_now(location: str = Query(..., description="城市 ID 或经纬度")) -> dict[str, Any]:
    return _ok(await weather_service.get_weather(location))


@router.get("/hourly")
async def weather_hourly(location: str = Query(...)) -> dict[str, Any]:
    return _ok(await weather_service.get_hourly(location))


@router.get("/minutely")
async def weather_minutely(location: str = Query(...)) -> dict[str, Any]:
    return _ok(await weather_service.get_minutely(location))


@router.get("/warnings")
async def weather_warnings(location: str = Query(...)) -> dict[str, Any]:
    return _ok(await weather_service.get_warnings(location))


@router.get("/astronomy")
async def weather_astronomy(
    location: str = Query(...),
    date: str | None = Query(None),
) -> dict[str, Any]:
    return _ok(await weather_service.get_astronomy(location, date))


@router.get("/indices")
async def weather_indices(
    location: str = Query(...),
    types: str = Query("1,2,3,4,5,6,8,9"),
) -> dict[str, Any]:
    return _ok(await weather_service.get_indices(location, types))


@router.get("/city/search")
async def weather_city_search(keyword: str = Query(..., min_length=1)) -> dict[str, Any]:
    return _ok(await weather_service.search_city(keyword))


@router.get("/locate")
async def weather_locate(request: Request, ip: str | None = Query(None)) -> dict[str, Any]:
    target_ip = (ip or "").strip() or get_client_ip(request)
    return _ok(await weather_service.locate_by_ip(target_ip))
