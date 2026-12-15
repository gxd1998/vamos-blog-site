from __future__ import annotations

import asyncio
import json
import logging
import re
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import quote

import aiosqlite
import httpx

from app.config import get_settings
from app.db import open_db
from app.services.novel_parser import parse_novel_file

logger = logging.getLogger(__name__)

INITIAL_STATE_RE = re.compile(r"window\.__INITIAL_STATE__\s*=\s*(\{.*?\})\s*;", re.DOTALL)
LD_JSON_RE = re.compile(
    r'<script[^>]*type="application/ld\+json"[^>]*>(.*?)</script>', re.DOTALL | re.IGNORECASE
)
MOBILE_UA = (
    "Mozilla/5.0 (Linux; Android 10; HD1913) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36"
)
DESKTOP_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)


class NovelService:
    """藏书阁核心服务：番茄直连搜索/预览、本地 tomato-novel-downloader 异步任务与每日追更。"""

    def __init__(self) -> None:
        self._client = httpx.AsyncClient(timeout=12.0, follow_redirects=True)
        self._worker_task: asyncio.Task | None = None
        self._scheduler_task: asyncio.Task | None = None
        self._stop_event = asyncio.Event()

    def start_background_tasks(self) -> None:
        settings = get_settings()
        self._stop_event.clear()
        if settings.novel_worker_enabled and self._worker_task is None:
            self._worker_task = asyncio.create_task(self._worker_loop(), name="novel-job-worker")
        if settings.novel_auto_update_enabled and self._scheduler_task is None:
            self._scheduler_task = asyncio.create_task(self._scheduler_loop(), name="novel-auto-updater")

    async def stop_background_tasks(self) -> None:
        self._stop_event.set()
        for t in (self._worker_task, self._scheduler_task):
            if t and not t.done():
                t.cancel()
                try:
                    await t
                except asyncio.CancelledError:
                    pass
        self._worker_task = None
        self._scheduler_task = None
        await self._client.aclose()

    def _dl_headers(self) -> dict[str, str]:
        return {
            "x-tomato-password": get_settings().novel_downloader_password,
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

    # ==================== 下载器健康与通信 ====================

    async def downloader_health(self) -> bool:
        try:
            url = f"{get_settings().novel_downloader_url.rstrip('/')}/api/status"
            resp = await self._client.get(url, headers=self._dl_headers(), timeout=4.0)
            return resp.status_code < 300
        except Exception:
            return False

    async def cache_cover(self, book_id: str, remote_url: str) -> str:
        if not remote_url or remote_url.startswith("/media/"):
            return remote_url
        cover_dir = get_settings().novel_cover_path
        safe_id = re.sub(r"[^\w-]+", "_", str(book_id))
        for ext in (".jpg", ".jpeg", ".png", ".webp"):
            if (cover_dir / f"{safe_id}{ext}").exists():
                return f"/media/novel-covers/{safe_id}{ext}"
        try:
            resp = await self._client.get(
                remote_url,
                headers={"User-Agent": DESKTOP_UA},
                timeout=8.0,
            )
            if resp.status_code == 200 and len(resp.content) > 500:
                ctype = resp.headers.get("content-type", "")
                ext = ".webp" if "webp" in ctype else ".png" if "png" in ctype else ".jpg"
                (cover_dir / f"{safe_id}{ext}").write_bytes(resp.content)
                return f"/media/novel-covers/{safe_id}{ext}"
        except Exception:
            pass
        return remote_url

    # ==================== 搜索与预览 ====================

    async def search(self, keyword: str) -> list[dict[str, Any]]:
        # 1. 优先直连番茄官方搜索
        try:
            url = (
                f"{get_settings().novel_direct_search_url}"
                f"?device_platform=android&parent_enterfrom=novel_channel_search.tab."
                f"&offset=0&aid=1967&q={quote(keyword)}"
            )
            resp = await self._client.get(
                url, headers={"User-Agent": MOBILE_UA, "Accept": "application/json"}
            )
            body = resp.json()
            ret_data = (body.get("data") or {}).get("ret_data") or []
            if ret_data:
                return await self._normalize_search(ret_data)
        except Exception as exc:
            logger.warning("番茄直连搜索失败，回退下载器: %s", exc)

        # 2. 回退下载器搜索
        try:
            url = f"{get_settings().novel_downloader_url.rstrip('/')}/api/search?q={quote(keyword)}"
            resp = await self._client.get(url, headers=self._dl_headers())
            items = (resp.json() or {}).get("items") or []
            return await self._normalize_search(items)
        except Exception as exc:
            logger.warning("下载器搜索失败: %s", exc)
            return []

    async def _normalize_search(self, items: list[dict[str, Any]]) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        for item in items:
            if not isinstance(item, dict):
                continue
            raw = item.get("raw") if isinstance(item.get("raw"), dict) else item
            bid = str(item.get("book_id") or raw.get("book_id") or "")
            if not bid:
                continue
            cover = next(
                (
                    str(v)
                    for v in (
                        raw.get("audio_thumb_uri"),
                        raw.get("audio_thumb_uri_hd"),
                        raw.get("thumb_url"),
                        raw.get("detail_page_thumb_url"),
                        raw.get("expand_thumb_url"),
                    )
                    if v
                ),
                "",
            )
            out.append(
                {
                    "book_id": bid,
                    "title": str(raw.get("book_name") or raw.get("title") or ""),
                    "author": str(item.get("author") or raw.get("author") or ""),
                    "description": str(raw.get("abstract") or raw.get("description") or ""),
                    "word_count": int(raw.get("word_count") or raw.get("wordNumber") or 0),
                    "cover_url": cover,
                }
            )
        return out

    async def preview(self, book_id: str) -> dict[str, Any]:
        # 1. 直连番茄 Web 端解析 __INITIAL_STATE__
        try:
            resp = await self._client.get(
                f"https://fanqienovel.com/page/{quote(book_id)}",
                headers={"User-Agent": DESKTOP_UA, "Accept-Language": "zh-CN,zh;q=0.9"},
            )
            if resp.status_code == 200:
                parsed = self._parse_fanqie_html(book_id, resp.text)
                if parsed.get("book_name"):
                    return parsed
        except Exception as exc:
            logger.warning("番茄 Web 预览失败 (%s): %s", book_id, exc)

        # 2. 回退本地下载器预览
        try:
            url = f"{get_settings().novel_downloader_url.rstrip('/')}/api/preview/{quote(book_id)}"
            resp = await self._client.get(url, headers=self._dl_headers())
            data = resp.json()
            if isinstance(data, dict) and data:
                return data
        except Exception as exc:
            logger.warning("下载器预览失败 (%s): %s", book_id, exc)
        return {}

    @staticmethod
    def _parse_fanqie_html(book_id: str, html_text: str) -> dict[str, Any]:
        result: dict[str, Any] = {"book_id": book_id}
        m = INITIAL_STATE_RE.search(html_text)
        if m:
            try:
                root = json.loads(m.group(1))
                page = root.get("page") or {}
                if page.get("bookName"):
                    result["book_name"] = page["bookName"]
                    result["author"] = page.get("author") or page.get("authorName") or ""
                    result["description"] = page.get("abstract") or page.get("description") or ""
                    result["cover_url"] = page.get("thumbUrl") or page.get("thumbUri") or ""
                    result["word_count"] = int(page.get("wordNumber") or 0)
                    result["chapter_count"] = int(page.get("chapterTotal") or 0)
                    result["category"] = page.get("category") or ""
                    # 提取远端最新章节标题，用于精准追更比对（避免章节计数偏差漏更）
                    vols = page.get("chapterListWithVolume") or []
                    latest_title = ""
                    if isinstance(vols, list):
                        for vol in reversed(vols):
                            if isinstance(vol, list) and vol:
                                for ch in reversed(vol):
                                    if isinstance(ch, dict) and ch.get("title"):
                                        latest_title = str(ch["title"]).strip()
                                        break
                                if latest_title:
                                    break
                    if latest_title:
                        result["latest_chapter_title"] = latest_title
                    return result
            except Exception:
                pass

        for lm in LD_JSON_RE.finditer(html_text):
            try:
                node = json.loads(lm.group(1))
                if node.get("@type") == "NewsArticle":
                    headline = str(node.get("headline") or "")
                    result["book_name"] = re.sub(r"完整版在线免费阅读.*$", "", headline)
                    authors = node.get("author")
                    if isinstance(authors, list) and authors:
                        result["author"] = authors[0].get("name", "")
                    img = node.get("image")
                    if isinstance(img, list) and img:
                        result["cover_url"] = img[0]
                    elif isinstance(img, str):
                        result["cover_url"] = img
                elif node.get("description"):
                    result["description"] = str(node["description"])
            except Exception:
                continue
        return result

    # ==================== 书籍入库与任务提交 ====================

    async def save_or_update_book_from_preview(
        self, db: aiosqlite.Connection, book_id: str, preview: dict[str, Any]
    ) -> int:
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        title = str(preview.get("book_name") or preview.get("title") or book_id)
        author = str(preview.get("author") or "")
        desc = str(preview.get("description") or preview.get("abstract") or "")
        raw_cover = str(preview.get("cover_url") or "")
        cover = await self.cache_cover(book_id, raw_cover) if raw_cover else ""
        word_count = int(preview.get("word_count") or 0)
        category = str(preview.get("category") or "")

        async with db.execute("SELECT id, cover_url FROM novel_books WHERE book_id = ?", [book_id]) as c:
            existing = await c.fetchone()

        if existing:
            bid = int(existing["id"])
            await db.execute(
                """
                UPDATE novel_books
                SET title = COALESCE(NULLIF(?, ''), title),
                    author = COALESCE(NULLIF(?, ''), author),
                    description = COALESCE(NULLIF(?, ''), description),
                    cover_url = COALESCE(NULLIF(?, ''), cover_url),
                    word_count = CASE WHEN ? > 0 THEN ? ELSE word_count END,
                    category = COALESCE(NULLIF(?, ''), category),
                    updated_at = ?
                WHERE id = ?
                """,
                [title, author, desc, cover, word_count, word_count, category, now, bid],
            )
            return bid

        cur = await db.execute(
            """
            INSERT INTO novel_books
                (book_id, title, author, description, cover_url, category, status, word_count, download_status, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, 1, ?, 'none', ?, ?)
            """,
            [book_id, title, author, desc, cover, category, word_count, now, now],
        )
        return int(cur.lastrowid)

    async def submit_job(self, db: aiosqlite.Connection, db_book_id: int) -> dict[str, Any]:
        # 避免重复提交排队/进行中的任务
        async with db.execute(
            "SELECT * FROM novel_jobs WHERE book_id = ? AND status IN ('queued', 'running') ORDER BY id DESC LIMIT 1",
            [db_book_id],
        ) as c:
            existing = await c.fetchone()
            if existing:
                return dict(existing)

        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        cur = await db.execute(
            """
            INSERT INTO novel_jobs (book_id, status, progress_percent, message, created_at, updated_at)
            VALUES (?, 'queued', 0, '', ?, ?)
            """,
            [db_book_id, now, now],
        )
        await db.execute(
            "UPDATE novel_books SET download_status = 'downloading', updated_at = ? WHERE id = ?",
            [now, db_book_id],
        )
        await db.commit()
        async with db.execute("SELECT * FROM novel_jobs WHERE id = ?", [cur.lastrowid]) as c:
            return dict(await c.fetchone())

    @staticmethod
    def _normalize_chapter_title(title: str) -> str:
        return re.sub(r"[\s\u3000：:·\-—_“”\"'‘’、，,。！？!?（）()]+", "", title or "").lower()

    async def check_and_queue_update(
        self, db: aiosqlite.Connection, book_row: aiosqlite.Row
    ) -> dict[str, Any] | None:
        book_id = str(book_row["book_id"])
        if book_id.startswith("local_"):
            return None
        preview = await self.preview(book_id)
        remote_chapters = int(preview.get("chapter_count") or 0)
        local_chapters = int(book_row["chapters_count"] or 0)
        remote_latest_title = str(preview.get("latest_chapter_title") or "").strip()

        has_new = False
        if remote_latest_title:
            # 优先比对远端最新章标题是否已存在于本地末尾 10 章中，彻底避免切章数偏差误判
            norm_remote = self._normalize_chapter_title(remote_latest_title)
            async with db.execute(
                "SELECT title FROM novel_chapters WHERE book_id = ? ORDER BY chapter_index DESC LIMIT 10",
                [book_row["id"]],
            ) as c:
                recent_local = [self._normalize_chapter_title(r["title"]) for r in await c.fetchall()]
            if norm_remote and norm_remote not in recent_local:
                has_new = True
        else:
            # 兜底：无目录标题时比较章节数或总字数
            remote_words = int(preview.get("word_count") or 0)
            local_words = int(book_row["word_count"] or 0)
            if remote_chapters == 0 or remote_chapters > local_chapters or remote_words > local_words:
                has_new = True

        if not has_new:
            return None
        await self.save_or_update_book_from_preview(db, book_id, preview)
        return await self.submit_job(db, int(book_row["id"]))

    async def replace_chapters(
        self, db: aiosqlite.Connection, db_book_id: int, raw_bytes: bytes, fmt: str
    ) -> int:
        chapters = parse_novel_file(raw_bytes, fmt)
        if not chapters:
            return 0
        await db.execute("DELETE FROM novel_chapters WHERE book_id = ?", [db_book_id])
        await db.executemany(
            """
            INSERT INTO novel_chapters (book_id, chapter_index, title, word_count, content)
            VALUES (?, ?, ?, ?, ?)
            """,
            [(db_book_id, ch.chapter_index, ch.title, ch.word_count, ch.content) for ch in chapters],
        )
        total_words = sum(ch.word_count for ch in chapters)
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        await db.execute(
            """
            UPDATE novel_books
            SET chapters_count = ?, word_count = CASE WHEN ? > word_count THEN ? ELSE word_count END,
                download_status = 'done', updated_at = ?
            WHERE id = ?
            """,
            [len(chapters), total_words, total_words, now, db_book_id],
        )
        await db.commit()
        return len(chapters)

    # ==================== 后台异步 Worker 与定时追更 ====================

    async def _worker_loop(self) -> None:
        logger.info("Novel async job worker started")
        while not self._stop_event.is_set():
            try:
                await self._process_one_pending_job()
            except asyncio.CancelledError:
                break
            except Exception as exc:
                logger.error("Novel worker 轮询异常: %s", exc)
            try:
                await asyncio.wait_for(self._stop_event.wait(), timeout=5.0)
            except asyncio.TimeoutError:
                pass

    async def _process_one_pending_job(self) -> None:
        db = await open_db()
        try:
            async with db.execute(
                "SELECT * FROM novel_jobs WHERE status = 'queued' ORDER BY id ASC LIMIT 1"
            ) as c:
                job = await c.fetchone()
            if not job:
                return

            async with db.execute("SELECT * FROM novel_books WHERE id = ?", [job["book_id"]]) as c:
                book = await c.fetchone()
            if not book:
                await self._fail_job(db, int(job["id"]), int(job["book_id"]), "书籍记录不存在")
                return

            await self._run_single_job(db, dict(job), dict(book))
        finally:
            await db.close()

    async def _run_single_job(
        self, db: aiosqlite.Connection, job: dict[str, Any], book: dict[str, Any]
    ) -> None:
        job_id = int(job["id"])
        db_book_id = int(book["id"])
        tomato_id = str(book["book_id"])
        base = get_settings().novel_downloader_url.rstrip("/")

        try:
            resp = await self._client.post(
                f"{base}/api/jobs",
                json={"book_id": tomato_id},
                headers=self._dl_headers(),
            )
            created = resp.json()
            dl_job_id = created.get("id")
            if not dl_job_id:
                await self._fail_job(db, job_id, db_book_id, "下载器未返回任务 ID")
                return
        except Exception as exc:
            await self._fail_job(db, job_id, db_book_id, f"创建下载任务失败: {exc}")
            return

        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        await db.execute(
            "UPDATE novel_jobs SET downloader_job_id = ?, status = 'running', updated_at = ? WHERE id = ?",
            [int(dl_job_id), now, job_id],
        )
        await db.commit()

        final_info: dict[str, Any] | None = None
        for _ in range(900):  # 最多轮询 30 分钟
            if self._stop_event.is_set():
                return
            try:
                resp = await self._client.get(
                    f"{base}/api/jobs?id={dl_job_id}", headers=self._dl_headers()
                )
                items = (resp.json() or {}).get("items") or []
                info = items[0] if items else None
            except Exception as exc:
                await self._fail_job(db, job_id, db_book_id, f"轮询下载状态失败: {exc}")
                return

            if not info:
                await self._fail_job(db, job_id, db_book_id, "下载器返回空任务")
                return

            # 自动响应交互式书名/格式选择
            await self._handle_choices(base, int(dl_job_id), info)

            progress = info.get("progress") or {}
            pct = int(progress.get("percent") or 0) if isinstance(progress, dict) else 0
            await db.execute(
                "UPDATE novel_jobs SET progress_percent = ?, updated_at = ? WHERE id = ?",
                [pct, datetime.now().strftime("%Y-%m-%d %H:%M:%S"), job_id],
            )
            await db.commit()

            st = str(info.get("state") or "").lower()
            if st == "done":
                final_info = info
                break
            if st in {"failed", "canceled"}:
                await self._fail_job(db, job_id, db_book_id, str(info.get("message") or st))
                return

            await asyncio.sleep(2.0)

        if not final_info:
            await self._fail_job(db, job_id, db_book_id, "下载任务超时")
            return

        rel_path = self._derive_file_path(book, final_info)
        if not rel_path:
            await self._fail_job(db, job_id, db_book_id, "未能定位下载生成的小说文件")
            return

        full_path = get_settings().novel_save_path / rel_path
        if not full_path.exists():
            await self._fail_job(db, job_id, db_book_id, f"小说文件不存在: {rel_path}")
            return

        fmt = "epub" if rel_path.lower().endswith(".epub") else "txt"
        await db.execute(
            "UPDATE novel_books SET file_path = ?, file_format = ? WHERE id = ?",
            [rel_path, fmt, db_book_id],
        )
        raw = full_path.read_bytes()
        count = await self.replace_chapters(db, db_book_id, raw, fmt)
        if count <= 0:
            await self._fail_job(db, job_id, db_book_id, "章节解析结果为空")
            return

        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        await db.execute(
            "UPDATE novel_jobs SET status = 'done', progress_percent = 100, message = '', updated_at = ? WHERE id = ?",
            [now, job_id],
        )
        await db.commit()
        logger.info("小说下载与解析完成: %s (%d 章)", book["title"], count)

    async def _handle_choices(self, base: str, dl_job_id: int, info: dict[str, Any]) -> None:
        name_opts = info.get("book_name_options")
        if isinstance(name_opts, list) and name_opts:
            val = str(name_opts[0].get("value") or "")
            if val:
                try:
                    await self._client.post(
                        f"{base}/api/jobs/{dl_job_id}/book_name",
                        json={"value": val},
                        headers=self._dl_headers(),
                    )
                except Exception:
                    pass

        fmt_opts = info.get("format_options")
        if isinstance(fmt_opts, list) and fmt_opts:
            chosen = str(fmt_opts[0].get("value") or "")
            for opt in fmt_opts:
                v = str(opt.get("value") or "")
                if "txt" in v.lower():
                    chosen = v
                    break
            if chosen:
                try:
                    await self._client.post(
                        f"{base}/api/jobs/{dl_job_id}/format",
                        json={"value": chosen},
                        headers=self._dl_headers(),
                    )
                except Exception:
                    pass

    @staticmethod
    def _derive_file_path(book: dict[str, Any], info: dict[str, Any]) -> str | None:
        save_dir = get_settings().novel_save_path
        save_str = str(save_dir)
        for key in ("path", "file_path", "filePath", "output_path", "download_path"):
            val = info.get(key)
            if isinstance(val, str) and val.strip():
                p = val.strip()
                if p.startswith(save_str):
                    p = p[len(save_str) :]
                p = p.lstrip("/\\").replace("\\", "/")
                if (save_dir / p).exists():
                    return p

        names = [n for n in (info.get("title"), book.get("title"), book.get("book_id")) if n]
        for n in names:
            safe = re.sub(r'[\\/:*?"<>|]', "_", str(n)).strip()
            for candidate in (
                f"{safe}.txt",
                f"{safe}/{safe}.txt",
                f"{n}.txt",
                f"{safe}.epub",
                f"{safe}/{safe}.epub",
                f"{n}.epub",
            ):
                if (save_dir / candidate).exists():
                    return candidate.replace("\\", "/")

        if save_dir.is_dir():
            for entry in sorted(save_dir.iterdir(), key=lambda p: p.stat().st_mtime, reverse=True):
                if entry.is_file() and entry.suffix.lower() in {".txt", ".epub"}:
                    if any(str(n) in entry.name for n in names):
                        return entry.name
        return None

    @staticmethod
    async def _fail_job(db: aiosqlite.Connection, job_id: int, db_book_id: int, msg: str) -> None:
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        await db.execute(
            "UPDATE novel_jobs SET status = 'failed', message = ?, updated_at = ? WHERE id = ?",
            [msg[:500], now, job_id],
        )
        await db.execute(
            "UPDATE novel_books SET download_status = 'failed', updated_at = ? WHERE id = ?",
            [now, db_book_id],
        )
        await db.commit()

    async def _scheduler_loop(self) -> None:
        """每天凌晨指定小时自动检查连载小说更新。"""
        last_run_date = ""
        target_hour = get_settings().novel_auto_update_hour
        while not self._stop_event.is_set():
            now = datetime.now()
            today = now.strftime("%Y-%m-%d")
            if now.hour == target_hour and last_run_date != today:
                last_run_date = today
                logger.info("触发每日小说自动追更 (%s)", today)
                try:
                    await self.update_all_unfinished()
                except Exception as exc:
                    logger.error("每日自动追更异常: %s", exc)
            try:
                await asyncio.wait_for(self._stop_event.wait(), timeout=300.0)
            except asyncio.TimeoutError:
                pass

    async def update_all_unfinished(self) -> dict[str, int]:
        db = await open_db()
        submitted = 0
        up_to_date = 0
        try:
            async with db.execute(
                "SELECT * FROM novel_books WHERE status != 2 AND book_id NOT LIKE 'local_%'"
            ) as c:
                books = await c.fetchall()
            for b in books:
                try:
                    job = await self.check_and_queue_update(db, b)
                    if job:
                        submitted += 1
                    else:
                        up_to_date += 1
                except Exception as exc:
                    logger.warning("检查追更失败 (%s): %s", b["title"], exc)
        finally:
            await db.close()
        return {"submitted": submitted, "up_to_date": up_to_date}


novel_service = NovelService()
