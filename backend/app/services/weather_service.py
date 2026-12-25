from __future__ import annotations

import asyncio
import ipaddress
import logging
from datetime import datetime, timedelta, timezone
from typing import Any

import httpx
from fastapi import HTTPException

from app.cache import app_cache
from app.config import get_settings

logger = logging.getLogger(__name__)

DEFAULT_FALLBACK_CITY: dict[str, Any] = {
    "id": "101180102",
    "name": "巩义",
    "adm1": "河南省",
    "adm2": "郑州",
    "lon": "112.98",
    "lat": "34.75",
    "source": "fallback",
}

_CN_TZ = timezone(timedelta(hours=8))

# 常用城市坐标预置，避免高频城市额外查一次 GeoAPI
_KNOWN_CITY_COORDS: dict[str, tuple[str, str, str]] = {
    "101180102": ("34.75", "112.98", "+08:00"),  # 巩义
    "101180101": ("34.75", "113.66", "+08:00"),  # 郑州
    "101010100": ("39.90", "116.41", "+08:00"),  # 北京
    "101020100": ("31.23", "121.47", "+08:00"),  # 上海
    "101210101": ("30.28", "120.15", "+08:00"),  # 杭州
    "101280601": ("22.54", "114.05", "+08:00"),  # 深圳
}

_COMPASS_TO_CN: dict[str, str] = {
    "n": "北风",
    "nne": "东北风",
    "ne": "东北风",
    "ene": "东北风",
    "e": "东风",
    "ese": "东南风",
    "se": "东南风",
    "sse": "东南风",
    "s": "南风",
    "ssw": "西南风",
    "sw": "西南风",
    "wsw": "西南风",
    "w": "西风",
    "wnw": "西北风",
    "nw": "西北风",
    "nnw": "西北风",
}

_ALERT_COLOR_TO_LEVEL: dict[str, str] = {
    "white": "白色",
    "blue": "蓝色",
    "yellow": "黄色",
    "orange": "橙色",
    "red": "红色",
}


def _parse_utc_offset(offset_str: str | None) -> tuple[timezone, str]:
    s = (offset_str or "+08:00").strip()
    try:
        sign = -1 if s.startswith("-") else 1
        body = s.lstrip("+-")
        hh, mm = body.split(":", 1)
        delta = timedelta(hours=int(hh), minutes=int(mm)) * sign
        norm = f"{'-' if sign < 0 else '+'}{int(hh):02d}:{int(mm):02d}"
        return timezone(delta), norm
    except Exception:
        return _CN_TZ, "+08:00"


def _to_local_dt(iso_str: str | None, tz: timezone) -> datetime | None:
    if not iso_str:
        return None
    try:
        raw = iso_str.strip()
        if raw.endswith("Z"):
            raw = raw[:-1] + "+00:00"
        dt = datetime.fromisoformat(raw)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(tz)
    except Exception:
        return None


def _to_local_iso(iso_str: str | None, tz: timezone, offset_str: str) -> str:
    dt = _to_local_dt(iso_str, tz)
    if dt is None:
        return iso_str or ""
    return f"{dt.strftime('%Y-%m-%dT%H:%M')}{offset_str}"


def _to_local_hhmm(iso_str: str | None, tz: timezone) -> str:
    dt = _to_local_dt(iso_str, tz)
    return dt.strftime("%H:%M") if dt else ""


def _to_local_date(iso_str: str | None, tz: timezone) -> str:
    dt = _to_local_dt(iso_str, tz)
    return dt.strftime("%Y-%m-%d") if dt else ""


def _num_val(obj: Any) -> float | None:
    if isinstance(obj, dict):
        obj = obj.get("value")
    if obj is None or obj == "":
        return None
    try:
        return float(obj)
    except (TypeError, ValueError):
        return None


def _round_str(obj: Any, default: str = "--") -> str:
    val = _num_val(obj)
    return str(round(val)) if val is not None else default


def _frac_pct_str(val: Any, default: str = "0") -> str:
    v = _num_val(val)
    if v is None:
        return default
    pct = round(v * 100) if v <= 1.0 else round(v)
    return str(max(0, min(100, pct)))


def _wind_dir_cn(wind: dict[str, Any] | None) -> str:
    if not isinstance(wind, dict):
        return "微风"
    d = wind.get("direction") or {}
    if isinstance(d, dict):
        compass = str(d.get("compass") or "").strip().lower()
        if compass in _COMPASS_TO_CN:
            return _COMPASS_TO_CN[compass]
        deg = _num_val(d.get("degree"))
        if deg is not None:
            dirs = ["北风", "东北风", "东风", "东南风", "南风", "西南风", "西风", "西北风"]
            return dirs[int(((deg % 360) + 22.5) // 45) % 8]
    return "微风"


def _vis_km_str(vis_obj: Any) -> str:
    val = _num_val(vis_obj)
    if val is None:
        return "--"
    unit = str(vis_obj.get("unit") or "").lower() if isinstance(vis_obj, dict) else ""
    if unit == "m":
        return str(round(val / 1000.0))
    return str(round(val))


def _wind_speed_kmh_str(speed_obj: Any) -> str:
    val = _num_val(speed_obj)
    if val is None:
        return "0"
    unit = str(speed_obj.get("unit") or "").lower() if isinstance(speed_obj, dict) else ""
    if unit == "m/s":
        return str(round(val * 3.6))
    return str(round(val))


class WeatherService:
    """和风天气（已升级预报 v1 + 预警 v1）+ AI 天气总结服务（兼容网页端及安卓 App 返回格式）。"""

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
        """调用和风 v7 / geo v2 风格接口（响应含 code=200）。"""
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

    async def _call_qweather_v1(
        self, path: str, params: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        """调用和风新版 v1 接口（/weather/v1/*、/weatheralert/v1/*，成功无 code 字段）。"""
        base_url, api_key = self._require_qweather()
        url = f"{base_url}{path}"
        q = {"lang": "zh", **(params or {})}
        try:
            resp = await self._client.get(
                url,
                params=q,
                headers={"X-QW-Api-Key": api_key},
            )
        except httpx.HTTPError as exc:
            logger.warning("QWeather v1 请求异常 (%s): %s", path, exc)
            raise HTTPException(status_code=502, detail="和风天气 v1 接口请求失败") from exc

        try:
            data = resp.json()
        except ValueError as exc:
            raise HTTPException(status_code=502, detail="和风天气 v1 响应格式异常") from exc

        if resp.status_code >= 400 or (isinstance(data, dict) and data.get("error")):
            err = data.get("error") if isinstance(data, dict) else {}
            err = err if isinstance(err, dict) else {}
            raise HTTPException(
                status_code=502,
                detail=f"和风天气 v1 接口错误 status={err.get('status') or resp.status_code} detail={err.get('detail') or err.get('title') or ''}",
            )
        return data

    async def _resolve_coords(self, location: str) -> tuple[str, str, timezone, str]:
        """将城市 ID 或 'lon,lat' 解析为 v1 路径所需的 (lat, lon, tz, utcOffset)。"""
        loc = location.strip()
        if "," in loc:
            parts = [p.strip() for p in loc.split(",", 1)]
            try:
                lon_f, lat_f = float(parts[0]), float(parts[1])
                lat_s, lon_s = f"{lat_f:.2f}", f"{lon_f:.2f}"
                cached = app_cache.get(f"weather:qweather:coords:{loc}")
                offset = cached[2] if cached else "+08:00"
                tz, norm = _parse_utc_offset(offset)
                return lat_s, lon_s, tz, norm
            except ValueError:
                pass

        cache_key = f"weather:qweather:coords:{loc}"
        cached = app_cache.get(cache_key)
        if cached is not None:
            lat_s, lon_s, offset = cached
            tz, norm = _parse_utc_offset(offset)
            return lat_s, lon_s, tz, norm

        if loc in _KNOWN_CITY_COORDS:
            lat_s, lon_s, offset = _KNOWN_CITY_COORDS[loc]
            tz, norm = _parse_utc_offset(offset)
            return lat_s, lon_s, tz, norm

        cities = await self.search_city(loc)
        if not cities:
            raise HTTPException(status_code=404, detail=f"未找到城市坐标: {loc}")
        top = cities[0]
        lat_s = f"{float(top['lat']):.2f}"
        lon_s = f"{float(top['lon']):.2f}"
        offset = str(top.get("utcOffset") or "+08:00")
        app_cache.set(cache_key, (lat_s, lon_s, offset), 604800)
        tz, norm = _parse_utc_offset(offset)
        return lat_s, lon_s, tz, norm

    @staticmethod
    def _map_current_v1(raw: dict[str, Any], tz: timezone, offset_str: str) -> tuple[dict[str, Any], str]:
        cond = raw.get("condition") or {}
        wind = raw.get("wind") or {}
        precip = raw.get("precipitation") or {}
        obs_iso = _to_local_iso(raw.get("validTime"), tz, offset_str)
        now_mapped = {
            "obsTime": obs_iso,
            "temp": _round_str(raw.get("temperature")),
            "feelsLike": _round_str(raw.get("feelsLike")),
            "icon": str(cond.get("code") or "100"),
            "text": str(cond.get("text") or ""),
            "wind360": str(round(_num_val((wind.get("direction") or {}).get("degree")) or 0)),
            "windDir": _wind_dir_cn(wind),
            "windScale": str(wind.get("scale") if wind.get("scale") is not None else "0"),
            "windSpeed": _wind_speed_kmh_str(wind.get("speed")),
            "humidity": _frac_pct_str(raw.get("humidity"), "--"),
            "precip": str(_num_val(precip.get("amount")) or 0),
            "pressure": _round_str(raw.get("pressure")),
            "vis": _vis_km_str(raw.get("visibility")),
            "cloud": _frac_pct_str(raw.get("cloudCover"), "0"),
            "dew": _round_str(raw.get("dewPoint")),
        }
        return now_mapped, obs_iso

    @staticmethod
    def _map_daily_v1(days: list[dict[str, Any]], tz: timezone) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        for d in days:
            astro = d.get("astro") or {}
            daytime = d.get("daytime") or {}
            nighttime = d.get("nighttime") or {}
            day_cond = daytime.get("condition") or {}
            night_cond = nighttime.get("condition") or {}
            day_wind = daytime.get("wind") or {}
            night_wind = nighttime.get("wind") or {}
            day_precip = daytime.get("precipitation") or {}

            out.append(
                {
                    "fxDate": _to_local_date(d.get("forecastStartTime"), tz),
                    "sunrise": _to_local_hhmm(astro.get("sunrise"), tz),
                    "sunset": _to_local_hhmm(astro.get("sunset"), tz),
                    "moonrise": _to_local_hhmm(astro.get("moonrise"), tz),
                    "moonset": _to_local_hhmm(astro.get("moonset"), tz),
                    "moonPhase": str(astro.get("moonPhase") or ""),
                    "tempMax": _round_str(d.get("temperatureMax")),
                    "tempMin": _round_str(d.get("temperatureMin")),
                    "iconDay": str(day_cond.get("code") or "100"),
                    "textDay": str(day_cond.get("text") or ""),
                    "iconNight": str(night_cond.get("code") or day_cond.get("code") or "150"),
                    "textNight": str(night_cond.get("text") or day_cond.get("text") or ""),
                    "windDirDay": _wind_dir_cn(day_wind),
                    "windScaleDay": str(day_wind.get("scale") if day_wind.get("scale") is not None else "0"),
                    "windSpeedDay": _wind_speed_kmh_str(day_wind.get("speed")),
                    "windDirNight": _wind_dir_cn(night_wind),
                    "windScaleNight": str(night_wind.get("scale") if night_wind.get("scale") is not None else "0"),
                    "humidity": _frac_pct_str(daytime.get("humidity"), "--"),
                    "precip": str(_num_val(day_precip.get("amount")) or 0),
                    "pop": _frac_pct_str(day_precip.get("probability"), "0"),
                    "uvIndex": _round_str(d.get("uvIndexMax"), "0"),
                }
            )
        return out

    @staticmethod
    def _map_hourly_v1(hours: list[dict[str, Any]], tz: timezone, offset_str: str) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        for h in hours:
            cond = h.get("condition") or {}
            wind = h.get("wind") or {}
            precip = h.get("precipitation") or {}
            out.append(
                {
                    "fxTime": _to_local_iso(h.get("forecastTime"), tz, offset_str),
                    "temp": _round_str(h.get("temperature")),
                    "icon": str(cond.get("code") or "100"),
                    "text": str(cond.get("text") or ""),
                    "wind360": str(round(_num_val((wind.get("direction") or {}).get("degree")) or 0)),
                    "windDir": _wind_dir_cn(wind),
                    "windScale": str(wind.get("scale") if wind.get("scale") is not None else "0"),
                    "windSpeed": _wind_speed_kmh_str(wind.get("speed")),
                    "humidity": _frac_pct_str(h.get("humidity"), "--"),
                    "pop": _frac_pct_str(precip.get("probability"), "0"),
                    "precip": str(_num_val(precip.get("amount")) or 0),
                    "pressure": _round_str(h.get("pressure")),
                    "cloud": _frac_pct_str(h.get("cloudCover"), "0"),
                    "dew": _round_str(h.get("dewPoint")),
                }
            )
        return out

    @staticmethod
    def _map_alerts_v1(alerts: list[dict[str, Any]], tz: timezone, offset_str: str) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        for a in alerts:
            msg_code = str((a.get("messageType") or {}).get("code") or "").lower()
            if msg_code == "cancel":
                continue
            ev = a.get("eventType") or {}
            color = a.get("color") or {}
            color_code = str(color.get("code") or "").lower()
            text = str(a.get("description") or "").strip()
            instr = str(a.get("instruction") or "").strip()
            if not text:
                text = instr
            out.append(
                {
                    "id": str(a.get("id") or ""),
                    "sender": str(a.get("senderName") or ""),
                    "pubTime": _to_local_iso(a.get("issuedTime"), tz, offset_str),
                    "title": str(a.get("headline") or f"{ev.get('name', '')}预警"),
                    "startTime": _to_local_iso(a.get("onsetTime") or a.get("effectiveTime"), tz, offset_str),
                    "endTime": _to_local_iso(a.get("expireTime"), tz, offset_str),
                    "status": "active",
                    "level": _ALERT_COLOR_TO_LEVEL.get(color_code, color_code),
                    "severity": str(a.get("severity") or ""),
                    "severityColor": color_code.capitalize(),
                    "type": str(ev.get("code") or a.get("icon") or ""),
                    "typeName": str(ev.get("name") or ""),
                    "text": text,
                }
            )
        return out

    async def get_weather(self, location: str) -> dict[str, Any]:
        cache_key = f"weather:qweather:all:v1:{location}"
        cached = app_cache.get(cache_key)
        if cached is not None:
            return cached

        lat, lon, tz, offset_str = await self._resolve_coords(location)
        now_raw, daily_raw = await asyncio.gather(
            self._call_qweather_v1(f"/weather/v1/current/{lat}/{lon}"),
            self._call_qweather_v1(f"/weather/v1/daily/{lat}/{lon}", {"days": 15}),
        )

        now_mapped, update_iso = self._map_current_v1(now_raw, tz, offset_str)
        daily_mapped = self._map_daily_v1(daily_raw.get("days") or [], tz)

        result = {
            "now": now_mapped,
            "daily": daily_mapped,
            "updateTime": update_iso or datetime.now(tz).strftime(f"%Y-%m-%dT%H:%M{offset_str}"),
        }
        app_cache.set(cache_key, result, get_settings().weather_cache_ttl)
        # 同时写旧缓存键，供 get_minutely 的 AI 总结读取实时天气
        app_cache.set(f"weather:qweather:all:{location}", result, get_settings().weather_cache_ttl)
        return result

    async def get_hourly(self, location: str) -> dict[str, Any]:
        cache_key = f"weather:qweather:hourly:v1:{location}"
        cached = app_cache.get(cache_key)
        if cached is not None:
            return cached

        lat, lon, tz, offset_str = await self._resolve_coords(location)
        hourly_raw = await self._call_qweather_v1(
            f"/weather/v1/hourly/{lat}/{lon}", {"hours": 24}
        )
        hourly_mapped = self._map_hourly_v1(hourly_raw.get("hours") or [], tz, offset_str)
        result = {
            "hourly": hourly_mapped,
            "updateTime": datetime.now(tz).strftime(f"%Y-%m-%dT%H:%M{offset_str}"),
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
        cache_key = f"weather:qweather:warnings:v1:{location}"
        cached = app_cache.get(cache_key)
        if cached is not None:
            return cached

        lat, lon, tz, offset_str = await self._resolve_coords(location)
        alert_raw = await self._call_qweather_v1(f"/weatheralert/v1/current/{lat}/{lon}")
        alerts = alert_raw.get("alerts") or []
        warnings_mapped = self._map_alerts_v1(alerts, tz, offset_str)
        result = {
            "warnings": warnings_mapped,
            "updateTime": datetime.now(tz).strftime(f"%Y-%m-%dT%H:%M{offset_str}"),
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
            for c in cities:
                cid = str(c.get("id") or "")
                if cid and c.get("lat") and c.get("lon"):
                    try:
                        app_cache.set(
                            f"weather:qweather:coords:{cid}",
                            (f"{float(c['lat']):.2f}", f"{float(c['lon']):.2f}", str(c.get("utcOffset") or "+08:00")),
                            604800,
                        )
                    except (TypeError, ValueError):
                        pass
        return cities

    @staticmethod
    def _is_public_ip(ip: str) -> bool:
        try:
            addr = ipaddress.ip_address(ip.strip())
            return addr.is_global
        except ValueError:
            return False

    async def _lookup_ip_geo(self, ip: str) -> tuple[str | None, str | None]:
        """返回 (优先查和风的 location 关键字或经纬度, 人类可读城市名)。"""
        # 1. 国内最快：pconline
        try:
            resp = await self._client.get(
                "https://whois.pconline.com.cn/ipJson.jsp",
                params={"ip": ip, "json": "true"},
                timeout=3.5,
            )
            if resp.status_code == 200:
                text = resp.content.decode("gb18030", errors="replace").strip()
                import json

                data = json.loads(text)
                region = str(data.get("region") or "").strip()
                city = str(data.get("city") or "").strip()
                pro = str(data.get("pro") or "").strip()
                candidate = region or city or pro
                if candidate:
                    clean = candidate.rstrip("市县区省")
                    return clean or candidate, candidate
        except Exception as exc:
            logger.debug("pconline IP 定位跳过 (%s): %s", ip, exc)

        # 2. 备用：ip-api（全球通用，带经纬度）
        try:
            resp = await self._client.get(
                f"http://ip-api.com/json/{ip}",
                params={"lang": "zh-CN", "fields": "status,regionName,city,lat,lon"},
                timeout=3.5,
            )
            data = resp.json()
            if data.get("status") == "success":
                lon, lat = data.get("lon"), data.get("lat")
                city = str(data.get("city") or data.get("regionName") or "").strip()
                if lon is not None and lat is not None:
                    return f"{float(lon):.2f},{float(lat):.2f}", city
                if city:
                    return city.rstrip("市"), city
        except Exception as exc:
            logger.debug("ip-api IP 定位跳过 (%s): %s", ip, exc)

        return None, None

    async def locate_by_ip(self, ip: str) -> dict[str, Any]:
        """根据来访 IP 定位和风城市；若无法定位或为内网 IP，兜底返回河南省郑州市巩义市。"""
        if not ip or not self._is_public_ip(ip):
            return {**DEFAULT_FALLBACK_CITY, "ip": ip}

        cache_key = f"weather:ip_locate:{ip}"
        cached = app_cache.get(cache_key)
        if cached is not None:
            return cached

        query_loc, _label = await self._lookup_ip_geo(ip)
        if query_loc:
            try:
                cities = await self.search_city(query_loc)
                if cities:
                    top = cities[0]
                    result = {
                        "id": str(top.get("id") or DEFAULT_FALLBACK_CITY["id"]),
                        "name": str(top.get("name") or DEFAULT_FALLBACK_CITY["name"]),
                        "adm1": str(top.get("adm1") or ""),
                        "adm2": str(top.get("adm2") or ""),
                        "lon": str(top.get("lon") or ""),
                        "lat": str(top.get("lat") or ""),
                        "ip": ip,
                        "source": "ip",
                    }
                    app_cache.set(cache_key, result, 86400)
                    return result
            except Exception as exc:
                logger.warning("IP 城市转和风 ID 失败 (%s -> %s): %s", ip, query_loc, exc)

        fallback = {**DEFAULT_FALLBACK_CITY, "ip": ip}
        app_cache.set(cache_key, fallback, 1800)
        return fallback


weather_service = WeatherService()
