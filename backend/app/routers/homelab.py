from __future__ import annotations

import asyncio
import os
import platform
import shutil
import time
from pathlib import Path
from typing import Any

import aiosqlite
import httpx
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.db import get_db
from app.deps import require_admin

router = APIRouter(
    prefix="/api/admin/homelab",
    tags=["homelab"],
    dependencies=[Depends(require_admin)],
)


class ServicePayload(BaseModel):
    name: str = Field(..., min_length=1, max_length=64)
    url: str = Field(..., min_length=1, max_length=512)
    group_name: str = "自建服务"
    description: str = ""
    badge: str = "器"
    check_url: str = ""
    sort_order: int = 0


def _read_linux_meminfo() -> dict[str, int]:
    info: dict[str, int] = {}
    p = Path("/proc/meminfo")
    if not p.exists():
        return info
    for line in p.read_text(encoding="utf-8", errors="ignore").splitlines():
        if ":" not in line:
            continue
        k, rest = line.split(":", 1)
        parts = rest.strip().split()
        if parts and parts[0].isdigit():
            info[k.strip()] = int(parts[0]) * 1024  # bytes
    return info


def _read_uptime_seconds() -> int:
    p = Path("/proc/uptime")
    if p.exists():
        try:
            return int(float(p.read_text().split()[0]))
        except Exception:
            pass
    return 0


def _read_loadavg() -> list[float]:
    try:
        return [round(x, 2) for x in os.getloadavg()]
    except (AttributeError, OSError):
        return [0.0, 0.0, 0.0]


@router.get("/stats")
async def server_stats() -> dict[str, Any]:
    """零依赖读取宿主机实时负载、内存、磁盘与运行时长。"""
    mem = _read_linux_meminfo()
    mem_total = mem.get("MemTotal", 0)
    mem_avail = mem.get("MemAvailable", mem.get("MemFree", 0))
    mem_used = max(0, mem_total - mem_avail) if mem_total else 0

    disk_root = "/" if platform.system() != "Windows" else str(Path.cwd().anchor or "C:\\")
    du = shutil.disk_usage(disk_root)

    return {
        "hostname": platform.node(),
        "os": f"{platform.system()} {platform.release()}",
        "cpu_cores": os.cpu_count() or 1,
        "load_avg": _read_loadavg(),
        "uptime_seconds": _read_uptime_seconds(),
        "memory": {
            "total_mb": round(mem_total / 1048576),
            "used_mb": round(mem_used / 1048576),
            "available_mb": round(mem_avail / 1048576),
            "percent": round((mem_used / mem_total) * 100, 1) if mem_total else 0,
        },
        "disk": {
            "total_gb": round(du.total / (1024**3), 1),
            "used_gb": round(du.used / (1024**3), 1),
            "free_gb": round(du.free / (1024**3), 1),
            "percent": round((du.used / du.total) * 100, 1) if du.total else 0,
        },
    }


@router.get("/services")
async def list_services(db: aiosqlite.Connection = Depends(get_db)) -> list[dict[str, Any]]:
    async with db.execute(
        "SELECT * FROM homelab_services ORDER BY sort_order ASC, group_name ASC, id ASC"
    ) as c:
        return [dict(r) for r in await c.fetchall()]


@router.post("/services")
async def create_service(
    payload: ServicePayload, db: aiosqlite.Connection = Depends(get_db)
) -> dict[str, Any]:
    cur = await db.execute(
        """
        INSERT INTO homelab_services (name, url, group_name, description, badge, check_url, sort_order)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        [
            payload.name.strip(),
            payload.url.strip(),
            payload.group_name.strip() or "自建服务",
            payload.description.strip(),
            (payload.badge.strip() or payload.name.strip()[:1] or "器")[:2],
            payload.check_url.strip(),
            payload.sort_order,
        ],
    )
    await db.commit()
    async with db.execute("SELECT * FROM homelab_services WHERE id = ?", [cur.lastrowid]) as c:
        return dict(await c.fetchone())


@router.put("/services/{svc_id}")
async def update_service(
    svc_id: int, payload: ServicePayload, db: aiosqlite.Connection = Depends(get_db)
) -> dict[str, Any]:
    async with db.execute("SELECT id FROM homelab_services WHERE id = ?", [svc_id]) as c:
        if await c.fetchone() is None:
            raise HTTPException(status_code=404, detail="服务项不存在")
    await db.execute(
        """
        UPDATE homelab_services
        SET name = ?, url = ?, group_name = ?, description = ?, badge = ?, check_url = ?, sort_order = ?
        WHERE id = ?
        """,
        [
            payload.name.strip(),
            payload.url.strip(),
            payload.group_name.strip() or "自建服务",
            payload.description.strip(),
            (payload.badge.strip() or payload.name.strip()[:1] or "器")[:2],
            payload.check_url.strip(),
            payload.sort_order,
            svc_id,
        ],
    )
    await db.commit()
    async with db.execute("SELECT * FROM homelab_services WHERE id = ?", [svc_id]) as c:
        return dict(await c.fetchone())


@router.delete("/services/{svc_id}")
async def delete_service(svc_id: int, db: aiosqlite.Connection = Depends(get_db)) -> dict[str, Any]:
    await db.execute("DELETE FROM homelab_services WHERE id = ?", [svc_id])
    await db.commit()
    return {"deleted": True, "id": svc_id}


async def _probe_one(client: httpx.AsyncClient, svc: dict[str, Any]) -> dict[str, Any]:
    target = (svc.get("check_url") or svc.get("url") or "").strip()
    if not target.startswith(("http://", "https://")):
        return {"id": svc["id"], "online": False, "status_code": 0, "latency_ms": 0}
    start = time.monotonic()
    try:
        resp = await client.get(target)
        ms = int((time.monotonic() - start) * 1000)
        # 2xx / 3xx / 401 / 403 均说明目标 Web 服务进程存活在线
        online = resp.status_code < 500
        return {"id": svc["id"], "online": online, "status_code": resp.status_code, "latency_ms": ms}
    except Exception:
        ms = int((time.monotonic() - start) * 1000)
        return {"id": svc["id"], "online": False, "status_code": 0, "latency_ms": ms}


@router.get("/ping")
async def ping_services(db: aiosqlite.Connection = Depends(get_db)) -> dict[int, dict[str, Any]]:
    async with db.execute("SELECT id, url, check_url FROM homelab_services") as c:
        rows = [dict(r) for r in await c.fetchall()]
    if not rows:
        return {}
    async with httpx.AsyncClient(timeout=4.5, follow_redirects=True, verify=False) as client:
        results = await asyncio.gather(*[_probe_one(client, r) for r in rows])
    return {r["id"]: r for r in results}
