from __future__ import annotations

import logging
from datetime import datetime
from typing import Any

import httpx
from fastapi import HTTPException

from app.cache import app_cache
from app.config import get_settings

logger = logging.getLogger(__name__)


class CalendarService:
    """老黄历代理服务（对接聚合数据 Juhe，按天进程内缓存）。"""

    def __init__(self) -> None:
        self._client = httpx.AsyncClient(timeout=10.0)

    async def close(self) -> None:
        await self._client.aclose()

    def _require_juhe(self) -> tuple[str, str]:
        settings = get_settings()
        if not settings.juhe_calendar_key:
            raise HTTPException(status_code=503, detail="未配置聚合老黄历 API Key")
        return settings.juhe_calendar_base_url.rstrip("/"), settings.juhe_calendar_key

    async def _call_juhe(self, path: str, date_str: str) -> dict[str, Any]:
        base_url, key = self._require_juhe()
        url = f"{base_url}{path}"
        try:
            resp = await self._client.get(url, params={"key": key, "date": date_str})
            data = resp.json()
        except Exception as exc:
            logger.warning("Juhe 接口调用失败: %s", exc)
            raise HTTPException(status_code=502, detail="老黄历接口请求失败") from exc

        if data.get("error_code") != 0:
            reason = data.get("reason") or str(data.get("error_code"))
            raise HTTPException(status_code=502, detail=f"老黄历接口错误: {reason}")
        return data

    async def get_daily(self, date_str: str | None) -> dict[str, Any]:
        target_date = date_str or datetime.now().strftime("%Y-%m-%d")
        cache_key = f"juhe:calendar:daily:{target_date}"
        cached = app_cache.get(cache_key)
        if cached is not None:
            return cached

        data = await self._call_juhe("/laohuangli/d", target_date)
        result = data.get("result")
        if not result:
            raise HTTPException(status_code=502, detail="老黄历返回数据为空")
        app_cache.set(cache_key, result, get_settings().calendar_cache_ttl)
        return result

    async def get_hours(self, date_str: str | None) -> list[dict[str, Any]]:
        target_date = date_str or datetime.now().strftime("%Y-%m-%d")
        cache_key = f"juhe:calendar:hours:{target_date}"
        cached = app_cache.get(cache_key)
        if cached is not None:
            return cached

        data = await self._call_juhe("/laohuangli/h", target_date)
        result = data.get("result")
        if not result:
            raise HTTPException(status_code=502, detail="时辰宜忌返回数据为空")
        app_cache.set(cache_key, result, get_settings().calendar_cache_ttl)
        return result


calendar_service = CalendarService()
