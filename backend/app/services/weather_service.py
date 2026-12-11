from __future__ import annotations

import logging
from datetime import datetime
from typing import Any

import httpx
from fastapi import HTTPException

from app.cache import app_cache
from app.config import get_settings

logger = logging.getLogger(__name__)


class WeatherService:
    """和风天气 + AI 天气总结服务（兼容旧版及安卓 App 返回格式）。"""

    def __init__(self) -> None:
        self._client = httpx.AsyncClient(timeout=10.0)

    async def close(self) -> None:
        await self._client.aclose()

    def _require_qweather(self) -> tuple[str, str]:
        settings = get_settings()
        if not settings.qweather_api_key:
            raise HTTPException(status_code=503, detail="未配置和风天气 API Key")
        base_url = settings.qweather_base_url.rstrip("/")
        return base_url, settings.qweather_api_key

    async def _call_qweather(self, path: str, params: dict[str, Any]) -> dict[str, Any]:
        base_url, api_key = self._require_qweather()
        url = f"{base_url}{path}"
        try:
            resp = await self._client.get(
                url,
                params=params,
                headers={"X-QW-Api-Key": api_key},
            )
        except httpx.HTTPError as exc:
            logger.warning("QWeather 请求异常: %s", exc)
            raise HTTPException(status_code=502, detail="和风天气接口请求失败") from exc

        try:
            data = resp.json()
        except ValueError as exc:
            raise HTTPException(status_code=502, detail="和风天气响应格式异常") from exc

        if isinstance(data, dict) and data.get("error"):
            err = data["error"]
            raise HTTPException(
                status_code=502,
                detail=f"和风天气接口错误 status={err.get('status')} detail={err.get('detail')}",
            )
        if str(data.get("code")) != "200":
            raise HTTPException(
                status_code=502,
                detail=f"和风天气接口错误 code={data.get('code')}",
            )
        return data

    async def get_weather(self, location: str) -> dict[str, Any]:
        cache_key = f"weather:qweather:all:{location}"
        cached = app_cache.get(cache_key)
        if cached is not None:
            return cached

        now_data = await self._call_qweather("/v7/weather/now", {"location": location})
        daily_data = await self._call_qweather("/v7/weather/15d", {"location": location})

        result = {
            "now": now_data.get("now"),
            "daily": daily_data.get("daily"),
            "updateTime": now_data.get("updateTime"),
        }
        app_cache.set(cache_key, result, get_settings().weather_cache_ttl)
        return result

    async def get_hourly(self, location: str) -> dict[str, Any]:
        cache_key = f"weather:qweather:hourly:{location}"
        cached = app_cache.get(cache_key)
        if cached is not None:
            return cached

        hourly_data = await self._call_qweather("/v7/weather/24h", {"location": location})
        result = {
            "hourly": hourly_data.get("hourly"),
            "updateTime": hourly_data.get("updateTime"),
        }
        app_cache.set(cache_key, result, get_settings().weather_cache_ttl)
        return result

    @staticmethod
    def _is_summary_too_simple(summary: str | None) -> bool:
        if not summary:
            return True
        s = summary.strip()
        if len(s) <= 7:
            return True
        return ("无降水" in s) or ("无雨" in s) or (s == "未来两小时无降水")

    async def _ai_summarize(
        self, now: dict[str, Any] | None, minutely: list[dict[str, Any]] | None
    ) -> str | None:
        settings = get_settings()
        if not settings.ai_base_url or not settings.ai_api_key:
            return None

        parts: list[str] = []
        if now:
            line = f"当前天气：{now.get('text', '')}，温度{now.get('temp', '')}°"
            if now.get("windDir") and now.get("windScale"):
                line += f"，{now['windDir']}{now['windScale']}级"
            parts.append(line + "。")
        if minutely:
            rainy = 0
            max_precip = 0.0
            for item in minutely:
                try:
                    p = float(item.get("precip", 0) or 0)
                except (TypeError, ValueError):
                    p = 0.0
                if p > 0:
                    rainy += 1
                if p > max_precip:
                    max_precip = p
            parts.append(
                f"未来2小时共{len(minutely) * 5}分钟，其中约{rainy * 5}分钟有降水，最大降水量{max_precip:.2f}mm。"
            )
        parts.append("请生成一句温馨清晰的天气提醒。")

        system_prompt = (
            "你是天气助手，专门提供一句简短、清晰、有行动建议的天气提醒。\n"
            "要求：\n"
            "1. 只输出一句话，不超过 40 个字；\n"
            "2. 语气亲切自然，像家人提醒；\n"
            "3. 如果有雨，提醒带伞、注意路滑；\n"
            "4. 如果无雨但高温，提醒防暑、少出门；\n"
            "5. 不要输出多余解释，只返回提醒文案。"
        )
        url = f"{settings.ai_base_url.rstrip('/')}/chat/completions"
        payload = {
            "model": settings.ai_model or "deepseek-chat",
            "temperature": 0.5,
            "max_tokens": 120,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": "\n".join(parts)},
            ],
        }
        try:
            resp = await self._client.post(
                url,
                json=payload,
                headers={"Authorization": f"Bearer {settings.ai_api_key}"},
                timeout=8.0,
            )
            data = resp.json()
            content = data["choices"][0]["message"]["content"].strip()
            if content.startswith('"') and content.endswith('"'):
                content = content[1:-1].strip()
            return content or None
        except Exception as exc:
            logger.warning("AI 天气总结生成失败: %s", exc)
            return None

    async def get_minutely(self, location: str) -> dict[str, Any]:
        cache_key = f"weather:qweather:minutely:{location}"
        cached = app_cache.get(cache_key)
        if cached is not None:
            return cached

        minutely_data = await self._call_qweather("/v7/minutely/5m", {"location": location})
        result: dict[str, Any] = {
            "summary": minutely_data.get("summary"),
            "minutely": minutely_data.get("minutely"),
            "updateTime": minutely_data.get("updateTime"),
        }

        if self._is_summary_too_simple(result.get("summary")):
            cached_all = app_cache.get(f"weather:qweather:all:{location}")
            now_obj = cached_all.get("now") if isinstance(cached_all, dict) else None
            ai_summary = await self._ai_summarize(now_obj, result.get("minutely"))
            if ai_summary:
                result["summary"] = ai_summary
                result["summarySource"] = "ai"

        app_cache.set(cache_key, result, 600)
        return result

    async def get_warnings(self, location: str) -> dict[str, Any]:
        cache_key = f"weather:qweather:warnings:{location}"
        cached = app_cache.get(cache_key)
        if cached is not None:
            return cached

        warning_data = await self._call_qweather("/v7/warning/now", {"location": location})
        result = {
            "warnings": warning_data.get("warning"),
            "updateTime": warning_data.get("updateTime"),
        }
        app_cache.set(cache_key, result, 600)
        return result

    async def get_astronomy(self, location: str, date_str: str | None) -> dict[str, Any]:
        if not date_str:
            qdate = datetime.now().strftime("%Y%m%d")
        else:
            qdate = date_str.replace("-", "")
        cache_key = f"weather:qweather:astronomy:{location}:{qdate}"
        cached = app_cache.get(cache_key)
        if cached is not None:
            return cached

        astro = await self._call_qweather(
            "/v7/astronomy/sun", {"location": location, "date": qdate}
        )
        result = {
            "sunrise": astro.get("sunrise"),
            "sunset": astro.get("sunset"),
            "updateTime": astro.get("updateTime"),
        }
        app_cache.set(cache_key, result, 86400)
        return result

    async def get_indices(self, location: str, types: str = "1,2,3,4,5,6,8,9") -> dict[str, Any]:
        cache_key = f"weather:qweather:indices:{location}:{types}"
        cached = app_cache.get(cache_key)
        if cached is not None:
            return cached

        indices = await self._call_qweather(
            "/v7/indices/1d", {"location": location, "type": types}
        )
        result = {
            "indices": indices.get("daily"),
            "updateTime": indices.get("updateTime"),
        }
        app_cache.set(cache_key, result, get_settings().weather_cache_ttl)
        return result

    async def search_city(self, keyword: str) -> list[dict[str, Any]]:
        cache_key = f"weather:qweather:geo:{keyword}"
        cached = app_cache.get(cache_key)
        if cached is not None:
            return cached

        geo = await self._call_qweather("/geo/v2/city/lookup", {"location": keyword})
        cities = geo.get("location") or []
        if cities:
            app_cache.set(cache_key, cities, 86400)
        return cities


weather_service = WeatherService()
