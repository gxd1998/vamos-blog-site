from __future__ import annotations

import asyncio
import json
import logging
from datetime import date, datetime, timedelta
from typing import Any

import httpx
from fastapi import HTTPException

from app.cache import app_cache
from app.config import get_settings
from app.db import get_db_ctx

logger = logging.getLogger(__name__)

# 聚合数据常见的配额/限流错误码（遇到立即停止本轮预抓）
QUOTA_ERROR_CODES = {10012, 10013, 10014, 10020, 10021}


class JuheQuotaError(Exception):
    """聚合老黄历每日配额或频率达到上限。"""


class CalendarService:
    """老黄历服务：内存缓存 + SQLite 永久落库 + 夜间定时增量预抓。"""

    def __init__(self) -> None:
        self._client = httpx.AsyncClient(timeout=10.0)
        self._scheduler_task: asyncio.Task[None] | None = None
        self._prefetch_lock = asyncio.Lock()

    async def close(self) -> None:
        await self.stop_background_tasks()
        await self._client.aclose()

    def start_background_tasks(self) -> None:
        settings = get_settings()
        if not settings.calendar_prefetch_enabled:
            return
        if self._scheduler_task is None or self._scheduler_task.done():
            self._scheduler_task = asyncio.create_task(self._scheduler_loop())

    async def stop_background_tasks(self) -> None:
        if self._scheduler_task and not self._scheduler_task.done():
            self._scheduler_task.cancel()
            try:
                await self._scheduler_task
            except asyncio.CancelledError:
                pass
        self._scheduler_task = None

    @staticmethod
    def _normalize_date(date_str: str | None) -> str:
        if not date_str:
            return date.today().isoformat()
        raw = date_str.strip()
        try:
            return date.fromisoformat(raw).isoformat()
        except ValueError:
            return raw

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

        error_code = data.get("error_code")
        if error_code != 0:
            reason = str(data.get("reason") or error_code)
            if error_code in QUOTA_ERROR_CODES or ("超过" in reason) or ("次数" in reason):
                raise JuheQuotaError(f"{error_code}: {reason}")
            raise HTTPException(status_code=502, detail=f"老黄历接口错误: {reason}")
        return data

    async def _db_get(self, table: str, date_str: str) -> Any | None:
        async with get_db_ctx() as db:
            async with db.execute(
                f"SELECT payload FROM {table} WHERE date_str = ?",
                (date_str,),
            ) as cur:
                row = await cur.fetchone()
        if not row:
            return None
        try:
            return json.loads(row["payload"])
        except Exception:
            return None

    async def _db_put(self, table: str, date_str: str, payload: Any) -> None:
        raw = json.dumps(payload, ensure_ascii=False)
        async with get_db_ctx() as db:
            await db.execute(
                f"INSERT OR REPLACE INTO {table} (date_str, payload, created_at) "
                "VALUES (?, ?, datetime('now', 'localtime'))",
                (date_str, raw),
            )
            await db.commit()

    async def get_daily(self, date_str: str | None) -> dict[str, Any]:
        target_date = self._normalize_date(date_str)
        cache_key = f"juhe:calendar:daily:{target_date}"

        cached = app_cache.get(cache_key)
        if cached is not None:
            return cached

        db_cached = await self._db_get("calendar_daily_cache", target_date)
        if db_cached is not None:
            app_cache.set(cache_key, db_cached, get_settings().calendar_cache_ttl)
            return db_cached

        try:
            data = await self._call_juhe("/laohuangli/d", target_date)
        except JuheQuotaError as exc:
            raise HTTPException(status_code=429, detail=f"老黄历接口今日额度已用尽: {exc}") from exc

        result = data.get("result")
        if not result:
            raise HTTPException(status_code=502, detail="老黄历返回数据为空")

        await self._db_put("calendar_daily_cache", target_date, result)
        app_cache.set(cache_key, result, get_settings().calendar_cache_ttl)
        return result

    async def get_hours(self, date_str: str | None) -> list[dict[str, Any]]:
        target_date = self._normalize_date(date_str)
        cache_key = f"juhe:calendar:hours:{target_date}"

        cached = app_cache.get(cache_key)
        if cached is not None:
            return cached

        db_cached = await self._db_get("calendar_hours_cache", target_date)
        if db_cached is not None:
            app_cache.set(cache_key, db_cached, get_settings().calendar_cache_ttl)
            return db_cached

        try:
            data = await self._call_juhe("/laohuangli/h", target_date)
        except JuheQuotaError as exc:
            raise HTTPException(status_code=429, detail=f"老黄历接口今日额度已用尽: {exc}") from exc

        result = data.get("result")
        if not result:
            raise HTTPException(status_code=502, detail="时辰宜忌返回数据为空")

        await self._db_put("calendar_hours_cache", target_date, result)
        app_cache.set(cache_key, result, get_settings().calendar_cache_ttl)
        return result

    async def prefetch_upcoming(
        self,
        days: int | None = None,
        max_per_run: int | None = None,
    ) -> dict[str, Any]:
        """增量预抓未来 N 天的每日老黄历，已入库的日期跳过，遇到配额上限立即停止。"""
        settings = get_settings()
        target_days = max(1, days if days is not None else settings.calendar_prefetch_days)
        cap = max(1, max_per_run if max_per_run is not None else settings.calendar_prefetch_max_per_run)

        if not settings.juhe_calendar_key:
            return {"skipped": True, "reason": "未配置聚合老黄历 API Key"}

        async with self._prefetch_lock:
            today = date.today()
            wanted = [(today + timedelta(days=i)).isoformat() for i in range(target_days)]

            async with get_db_ctx() as db:
                placeholders = ",".join("?" for _ in wanted)
                async with db.execute(
                    f"SELECT date_str FROM calendar_daily_cache WHERE date_str IN ({placeholders})",
                    wanted,
                ) as cur:
                    existing = {row["date_str"] for row in await cur.fetchall()}

            missing = [d for d in wanted if d not in existing]
            to_fetch = missing[:cap]

            fetched: list[str] = []
            failed: list[dict[str, str]] = []
            stopped_reason = ""
            consecutive_empty = 0

            for d in to_fetch:
                try:
                    data = await self._call_juhe("/laohuangli/d", d)
                    result = data.get("result")
                    if result:
                        await self._db_put("calendar_daily_cache", d, result)
                        app_cache.set(f"juhe:calendar:daily:{d}", result, settings.calendar_cache_ttl)
                        fetched.append(d)
                        consecutive_empty = 0
                    else:
                        failed.append({"date": d, "error": "上游暂无该日数据"})
                        consecutive_empty += 1
                        if consecutive_empty >= 2:
                            stopped_reason = f"上游暂未提供 {d} 及之后的老黄历数据，提前终止"
                            logger.info("老黄历预抓检测到上游日期边界，提前终止: %s", stopped_reason)
                            break
                except JuheQuotaError as exc:
                    stopped_reason = str(exc)
                    logger.warning("老黄历预抓触发配额上限，已停止: %s", exc)
                    break
                except Exception as exc:
                    failed.append({"date": d, "error": str(exc)})
                await asyncio.sleep(0.3)

            stats = await self.get_cache_stats()
            summary = {
                "target_days": target_days,
                "max_per_run": cap,
                "already_cached": len(existing),
                "remaining_missing": max(0, len(missing) - len(fetched)),
                "fetched_count": len(fetched),
                "fetched_dates": fetched,
                "failed": failed,
                "stopped_reason": stopped_reason,
                **stats,
            }
            logger.info(
                "老黄历预抓完成: 本轮新增 %d 天, 已缓存共 %d 天 (%s ~ %s)%s",
                len(fetched),
                stats["daily_count"],
                stats["min_date"] or "-",
                stats["max_date"] or "-",
                f", 提前停止: {stopped_reason}" if stopped_reason else "",
            )
            return summary

    async def get_cache_stats(self) -> dict[str, Any]:
        today = date.today()
        horizon_30 = [(today + timedelta(days=i)).isoformat() for i in range(30)]
        async with get_db_ctx() as db:
            async with db.execute(
                "SELECT COUNT(*) AS cnt, MIN(date_str) AS min_d, MAX(date_str) AS max_d "
                "FROM calendar_daily_cache"
            ) as cur:
                d_row = await cur.fetchone()
            async with db.execute("SELECT COUNT(*) AS cnt FROM calendar_hours_cache") as cur:
                h_row = await cur.fetchone()
            placeholders = ",".join("?" for _ in horizon_30)
            async with db.execute(
                f"SELECT COUNT(*) AS cnt FROM calendar_daily_cache WHERE date_str IN ({placeholders})",
                horizon_30,
            ) as cur:
                up_row = await cur.fetchone()

        return {
            "daily_count": d_row["cnt"],
            "hours_count": h_row["cnt"],
            "min_date": d_row["min_d"],
            "max_date": d_row["max_d"],
            "upcoming_30d_cached": up_row["cnt"],
            "upcoming_30d_missing": 30 - up_row["cnt"],
        }

    async def _scheduler_loop(self) -> None:
        settings = get_settings()
        # 启动后稍作延迟，先补抓一批（跳过已缓存日期）
        try:
            await asyncio.sleep(10)
            await self.prefetch_upcoming()
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            logger.warning("启动老黄历预抓失败: %s", exc)

        while True:
            now = datetime.now()
            target = now.replace(
                hour=settings.calendar_prefetch_hour,
                minute=settings.calendar_prefetch_minute,
                second=0,
                microsecond=0,
            )
            if target <= now:
                target += timedelta(days=1)
            wait_sec = max(60.0, (target - now).total_seconds())
            logger.info("老黄历夜间预抓已排程，下次执行时间: %s", target.strftime("%Y-%m-%d %H:%M:%S"))
            await asyncio.sleep(wait_sec)
            try:
                await self.prefetch_upcoming()
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                logger.warning("老黄历夜间预抓异常: %s", exc)


calendar_service = CalendarService()
