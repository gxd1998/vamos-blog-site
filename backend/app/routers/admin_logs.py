from __future__ import annotations

import glob
import gzip
import os
import re
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from typing import Any
from urllib.parse import unquote

import aiosqlite
from fastapi import APIRouter, Depends, Query

from app.db import get_db
from app.deps import require_admin

router = APIRouter(prefix="/api/admin", tags=["admin-logs"], dependencies=[Depends(require_admin)])

NGINX_LOG_GLOB = os.getenv("VAMOS_NGINX_ACCESS_LOG_GLOB", "/var/log/nginx/gxd99999.access.log*")

LOG_LINE_RE = re.compile(
    r'^(\S+) \S+ \S+ \[([^\]]+)\] "(\S+) (\S+) [^"]*" (\d+) (\d+) "([^"]*)" "([^"]*)"'
)
BOT_UA_RE = re.compile(
    r"spider|bot|crawl|slurp|bingpreview|headless|python-requests|curl|wget|bytespider|semrush|ahrefs|petalbot|yandex|mj12bot|dotbot|facebookexternalhit|lighthouse|uptimerobot",
    re.IGNORECASE,
)
STATIC_PATH_RE = re.compile(
    r"^(/assets/|/icons/|/uploads/|/media/|/favicon|/sw\.js|/manifest\.webmanifest|/robots\.txt)"
)
NOVEL_BOOK_RE = re.compile(r"/(?:api/)?novel/(?:books/|read/)?([^/?#]+)")
NOVEL_CHAPTER_RE = re.compile(r"/chapters/(\d+)")

KNOWN_MODELS: dict[str, str] = {
    "23127PN0CC": "小米 14",
    "24117RK2CC": "Redmi K80",
    "2211133C": "小米 13",
}


def _friendly_device(ua: str) -> tuple[str, bool]:
    if not ua or ua == "-":
        return "未知客户端", True
    if BOT_UA_RE.search(ua):
        m = re.search(r"([A-Za-z0-9._-]*(?:spider|bot|crawl)[A-Za-z0-9._-]*)", ua, re.IGNORECASE)
        return f"爬虫 · {m.group(1) if m else 'Bot'}", True

    is_wv = "; wv)" in ua or "Version/" in ua and "Android" in ua
    for code, label in KNOWN_MODELS.items():
        if code in ua:
            return f"{label} ({'App' if is_wv else '浏览器'})", False

    if "iPhone" in ua:
        return "iPhone", False
    if "iPad" in ua:
        return "iPad", False
    if "Android" in ua:
        m_mod = re.search(r"Android [^;]+;\s*([^;)]+)", ua)
        mod = m_mod.group(1).split(" Build/")[0].strip() if m_mod else ""
        if mod and mod not in ("K", "Mobile"):
            return f"{mod} ({'App' if is_wv else 'Android'})", False
        return "Android 设备", False
    if "Windows" in ua:
        return "Windows 电脑", False
    if "Macintosh" in ua or "Mac OS X" in ua:
        return "Mac 电脑", False
    if "Linux" in ua:
        return "Linux 设备", False
    return ua[:36], False


def _parse_nginx_time(raw_ts: str) -> datetime | None:
    # Example: 21/Dec/2026:22:47:24 +0800
    try:
        return datetime.strptime(raw_ts.split(" ")[0], "%d/%b/%Y:%H:%M:%S")
    except ValueError:
        return None


def _describe_action(method: str, path: str, book_map: dict[str, str]) -> tuple[str, str]:
    clean_path = unquote(path.split("?")[0])
    book_title = ""

    m_book = NOVEL_BOOK_RE.search(clean_path)
    if m_book:
        key = m_book.group(1)
        if key not in ("books", "jobs", "health", "search", "read", "import", "update-all"):
            book_title = book_map.get(key, "")

    if clean_path.startswith("/api/novel/books/") and "/chapters/" in clean_path:
        cm = NOVEL_CHAPTER_RE.search(clean_path)
        ch = f"第 {cm.group(1)} 章" if cm else "章节"
        return (f"阅读{ch}", book_title)
    if clean_path.startswith("/api/novel/books/") and clean_path.endswith("/progress"):
        return ("同步进度" if method == "POST" else "读取进度", book_title)
    if clean_path.startswith("/api/novel/books/") and clean_path.endswith("/chapters"):
        return ("查看目录", book_title)
    if clean_path.startswith("/api/novel/books/") and clean_path.endswith("/update"):
        return ("检查追更", book_title)
    if clean_path.startswith("/api/novel/books/") and clean_path.endswith("/download"):
        return ("下载全本", book_title)
    if clean_path == "/api/novel/search":
        return ("搜索小说", "")
    if clean_path == "/api/novel/books":
        return ("打开书架", "")
    if clean_path.startswith("/novel/read/"):
        return ("进入阅读页", book_title)
    if clean_path.startswith("/novel"):
        return ("浏览藏书阁", book_title)
    if clean_path.startswith("/api/music") or clean_path.startswith("/music"):
        return ("听雨留声机", "")
    if clean_path.startswith("/api/weather") or clean_path.startswith("/weather"):
        return ("查看天气", "")
    if clean_path.startswith("/api/calendar") or clean_path.startswith("/calendar"):
        return ("查看老黄历", "")
    if clean_path.startswith("/api/blog") or clean_path.startswith("/article"):
        return ("浏览文章", "")
    return (clean_path[:48], book_title)


@router.get("/access-logs")
async def get_access_logs(
    scope: str = Query(default="novel", pattern="^(novel|all)$"),
    days: int = Query(default=7, ge=1, le=30),
    hide_bots: bool = Query(default=True),
    limit: int = Query(default=120, ge=10, le=500),
    db: aiosqlite.Connection = Depends(get_db),
) -> dict[str, Any]:
    # Build book_id / numeric id -> title lookup
    book_map: dict[str, str] = {}
    async with db.execute("SELECT id, book_id, title FROM novel_books") as c:
        for r in await c.fetchall():
            book_map[str(r["book_id"])] = r["title"]
            book_map[str(r["id"])] = r["title"]

    # Active real readers from novel_progress
    readers: list[dict[str, Any]] = []
    async with db.execute(
        """
        SELECT p.reader_id,
               COUNT(*) AS book_count,
               MAX(p.updated_at) AS last_read_at,
               (SELECT b2.title FROM novel_progress p2
                JOIN novel_books b2 ON b2.id = p2.book_id
                WHERE p2.reader_id = p.reader_id
                ORDER BY p2.updated_at DESC LIMIT 1) AS last_book,
               (SELECT p3.chapter_index FROM novel_progress p3
                WHERE p3.reader_id = p.reader_id
                ORDER BY p3.updated_at DESC LIMIT 1) AS last_chapter
        FROM novel_progress p
        GROUP BY p.reader_id
        ORDER BY last_read_at DESC
        LIMIT 30
        """
    ) as c:
        for r in await c.fetchall():
            rid = str(r["reader_id"])
            display = "站长 (owner)" if rid == "owner" else (unquote(rid[2:]) if rid.startswith("u_") else rid)
            readers.append(
                {
                    "reader_id": rid,
                    "label": display,
                    "book_count": int(r["book_count"] or 0),
                    "last_book": r["last_book"] or "",
                    "last_chapter": int(r["last_chapter"] or 0),
                    "last_read_at": r["last_read_at"] or "",
                }
            )

    cutoff = datetime.now() - timedelta(days=days)
    log_files = sorted(glob.glob(NGINX_LOG_GLOB))

    total_hits = 0
    human_hits = 0
    bot_hits = 0
    daily_human: Counter[str] = Counter()
    daily_bot: Counter[str] = Counter()

    device_map: dict[tuple[str, str], dict[str, Any]] = {}
    events: list[dict[str, Any]] = []

    for fpath in log_files:
        opener = gzip.open if fpath.endswith(".gz") else open
        try:
            with opener(fpath, "rt", encoding="utf-8", errors="replace") as fh:
                for line in fh:
                    if scope == "novel" and "/novel" not in line:
                        continue
                    m = LOG_LINE_RE.match(line)
                    if not m:
                        continue
                    ip, raw_ts, method, path, status_str, _size, _ref, ua = m.groups()
                    if scope == "novel":
                        if not (path.startswith("/novel") or path.startswith("/api/novel")):
                            continue
                    else:
                        if STATIC_PATH_RE.match(path):
                            continue

                    dt = _parse_nginx_time(raw_ts)
                    if dt is None or dt < cutoff:
                        continue

                    day_str = dt.strftime("%Y-%m-%d")
                    time_str = dt.strftime("%Y-%m-%d %H:%M:%S")
                    device_label, is_bot = _friendly_device(ua)

                    # Treat single-word generic "android" UAs without browser markers as bots too
                    if not is_bot and ua.strip().lower() in ("android", "ios", "mozilla/5.0"):
                        is_bot = True
                        device_label = f"爬虫 · {ua.strip()}"

                    total_hits += 1
                    if is_bot:
                        bot_hits += 1
                        daily_bot[day_str] += 1
                        if hide_bots:
                            continue
                    else:
                        human_hits += 1
                        daily_human[day_str] += 1

                    # Skip noisy background polling endpoints from the recent event stream
                    clean_p = path.split("?")[0]
                    action_label, book_title = _describe_action(method, path, book_map)

                    key = (ip, device_label)
                    drec = device_map.get(key)
                    if drec is None:
                        drec = {
                            "ip": ip,
                            "device": device_label,
                            "is_bot": is_bot,
                            "hits": 0,
                            "last_seen": time_str,
                            "books": [],
                            "_book_set": set(),
                        }
                        device_map[key] = drec
                    drec["hits"] += 1
                    if time_str > drec["last_seen"]:
                        drec["last_seen"] = time_str
                    if book_title and book_title not in drec["_book_set"]:
                        drec["_book_set"].add(book_title)
                        drec["books"].append(book_title)

                    if clean_p in ("/api/novel/health", "/api/novel/jobs", "/api/health"):
                        continue

                    events.append(
                        {
                            "time": time_str,
                            "ip": ip,
                            "device": device_label,
                            "method": method,
                            "path": clean_p,
                            "action": action_label,
                            "book_title": book_title,
                            "status": int(status_str),
                            "is_bot": is_bot,
                        }
                    )
        except OSError:
            continue

    events.sort(key=lambda x: x["time"], reverse=True)
    devices = sorted(device_map.values(), key=lambda x: x["last_seen"], reverse=True)
    for d in devices:
        d.pop("_book_set", None)
        d["books"] = d["books"][:6]

    all_days = sorted(set(daily_human.keys()) | set(daily_bot.keys()))
    daily = [
        {"date": d, "human": daily_human[d], "bot": daily_bot[d]}
        for d in all_days
    ]

    return {
        "scope": scope,
        "days": days,
        "hide_bots": hide_bots,
        "summary": {
            "total_hits": total_hits,
            "human_hits": human_hits,
            "bot_hits": bot_hits,
            "unique_ips": len({d["ip"] for d in devices if not d["is_bot"]}),
            "daily": daily,
        },
        "readers": readers,
        "devices": devices[:40],
        "recent": events[:limit],
    }


@router.post("/novel/cleanup-bot-progress")
async def cleanup_bot_progress(db: aiosqlite.Connection = Depends(get_db)) -> dict[str, Any]:
    """清理爬虫或一次性匿名探测产生的单书 dev_xxx 垃圾阅读进度，不动 owner 和自定义同步名。"""
    cur = await db.execute(
        """
        DELETE FROM novel_progress
        WHERE reader_id LIKE 'dev_%'
          AND reader_id IN (
              SELECT reader_id FROM novel_progress
              WHERE reader_id LIKE 'dev_%'
              GROUP BY reader_id
              HAVING COUNT(*) = 1
          )
        """
    )
    await db.commit()
    return {"deleted": cur.rowcount}
