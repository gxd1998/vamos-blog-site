from __future__ import annotations

import re
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any

import aiosqlite
from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Request, UploadFile
from pydantic import BaseModel

from app.config import get_settings
from app.db import get_db
from app.deps import is_admin_request, require_admin
from app.services.novel_service import novel_service

router = APIRouter(prefix="/api/novel", tags=["novel"])


class ProgressPayload(BaseModel):
    chapter_index: int = 1
    char_offset: int = 0


class BookInfoPayload(BaseModel):
    title: str
    author: str = ""
    status: int | None = None


_BOT_UA_RE = re.compile(
    r"spider|bot|crawl|slurp|bingpreview|headless|python-requests|curl|wget|bytespider|semrush|ahrefs|petalbot|yandex",
    re.IGNORECASE,
)


def _is_bot_request(request: Request) -> bool:
    ua = (request.headers.get("user-agent") or "").strip()
    if not ua or ua.lower() in ("android", "ios", "mozilla/5.0"):
        return True
    return bool(_BOT_UA_RE.search(ua))


def _resolve_reader_id(request: Request) -> str:
    """管理员固定归属 owner（保留全部已有进度并跨端同步）；访客按设备/自定义书签 ID 隔离。"""
    if is_admin_request(request):
        return "owner"
    raw = (request.headers.get("X-Reader-Id") or request.query_params.get("reader_id") or "").strip()
    if not raw:
        return "guest_anon"
    cleaned = raw[:64]
    if cleaned.lower() == "owner":
        return "guest:owner"
    return cleaned


async def _find_book(db: aiosqlite.Connection, book_ref: str) -> aiosqlite.Row:
    async with db.execute("SELECT * FROM novel_books WHERE book_id = ?", [book_ref]) as c:
        row = await c.fetchone()
    if row is None and book_ref.isdigit():
        async with db.execute("SELECT * FROM novel_books WHERE id = ?", [int(book_ref)]) as c:
            row = await c.fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="书籍不存在")
    return row


@router.get("/health")
async def novel_health() -> dict[str, Any]:
    return {"healthy": await novel_service.downloader_health()}


@router.get("/search")
async def search_novels(keyword: str = Query(..., min_length=1)) -> list[dict[str, Any]]:
    return await novel_service.search(keyword.strip())


@router.get("/books")
async def list_books(
    request: Request,
    keyword: str | None = None,
    db: aiosqlite.Connection = Depends(get_db),
) -> list[dict[str, Any]]:
    reader_id = _resolve_reader_id(request)
    params: list[Any] = [reader_id]
    where = ""
    if keyword and keyword.strip():
        kw = f"%{keyword.strip()}%"
        where = "WHERE b.title LIKE ? OR b.author LIKE ?"
        params.extend([kw, kw])

    sql = f"""
        SELECT b.*, p.chapter_index AS progress_chapter, p.char_offset AS progress_offset,
               p.updated_at AS last_read_at
        FROM novel_books b
        LEFT JOIN novel_progress p ON p.book_id = b.id AND p.reader_id = ?
        {where}
        ORDER BY COALESCE(p.updated_at, b.updated_at) DESC, b.id DESC
    """
    async with db.execute(sql, params) as c:
        return [dict(r) for r in await c.fetchall()]


@router.get("/books/{book_ref}")
async def get_book_detail(
    book_ref: str,
    request: Request,
    db: aiosqlite.Connection = Depends(get_db),
) -> dict[str, Any]:
    reader_id = _resolve_reader_id(request)
    # 先查本地书架；不存在则去番茄实时预览
    async with db.execute("SELECT * FROM novel_books WHERE book_id = ?", [book_ref]) as c:
        local = await c.fetchone()
    if local:
        async with db.execute(
            "SELECT * FROM novel_progress WHERE book_id = ? AND reader_id = ?",
            [local["id"], reader_id],
        ) as c:
            prog = await c.fetchone()
        return {
            **dict(local),
            "in_shelf": True,
            "progress": dict(prog) if prog else None,
        }

    preview = await novel_service.preview(book_ref)
    if not preview:
        raise HTTPException(status_code=404, detail="未找到书籍信息，请稍后重试")
    return {
        "book_id": book_ref,
        "title": preview.get("book_name") or preview.get("title") or book_ref,
        "author": preview.get("author") or "",
        "description": preview.get("description") or "",
        "cover_url": preview.get("cover_url") or "",
        "word_count": int(preview.get("word_count") or 0),
        "chapters_count": int(preview.get("chapter_count") or 0),
        "category": preview.get("category") or "",
        "in_shelf": False,
        "download_status": "none",
    }


@router.post("/books/{book_id}/download")
async def download_book(book_id: str, db: aiosqlite.Connection = Depends(get_db)) -> dict[str, Any]:
    preview = await novel_service.preview(book_id)
    if not preview:
        raise HTTPException(status_code=502, detail="获取书籍信息失败，请稍后重试")
    db_book_id = await novel_service.save_or_update_book_from_preview(db, book_id, preview)
    job = await novel_service.submit_job(db, db_book_id)
    return {"book_id": book_id, "job": job}


@router.post("/books/{book_ref}/update")
async def update_book(book_ref: str, db: aiosqlite.Connection = Depends(get_db)) -> dict[str, Any]:
    book = await _find_book(db, book_ref)
    job = await novel_service.check_and_queue_update(db, book)
    if job is None:
        return {"updated": False, "message": "已是最新章节，无需更新"}
    return {"updated": True, "message": "已提交追更下载任务", "job": job}


@router.post("/books/update-all", dependencies=[Depends(require_admin)])
async def update_all_books() -> dict[str, int]:
    return await novel_service.update_all_unfinished()


@router.get("/books/{book_ref}/chapters")
async def list_chapters(book_ref: str, db: aiosqlite.Connection = Depends(get_db)) -> list[dict[str, Any]]:
    book = await _find_book(db, book_ref)
    sql = """
        SELECT id, chapter_index, title, word_count
        FROM novel_chapters
        WHERE book_id = ?
        ORDER BY chapter_index ASC
    """
    async with db.execute(sql, [book["id"]]) as c:
        return [dict(r) for r in await c.fetchall()]


@router.get("/books/{book_ref}/chapters/{chapter_index}")
async def get_chapter(
    book_ref: str,
    chapter_index: int,
    db: aiosqlite.Connection = Depends(get_db),
) -> dict[str, Any]:
    book = await _find_book(db, book_ref)
    async with db.execute(
        "SELECT * FROM novel_chapters WHERE book_id = ? AND chapter_index = ?",
        [book["id"], chapter_index],
    ) as c:
        ch = await c.fetchone()
    if ch is None:
        raise HTTPException(status_code=404, detail="章节不存在")

    async with db.execute(
        "SELECT MIN(chapter_index) AS first_idx, MAX(chapter_index) AS last_idx, COUNT(*) AS total FROM novel_chapters WHERE book_id = ?",
        [book["id"]],
    ) as c:
        bounds = await c.fetchone()

    return {
        **dict(ch),
        "book_title": book["title"],
        "book_key": book["book_id"],
        "total_chapters": bounds["total"],
        "has_prev": chapter_index > (bounds["first_idx"] or 1),
        "has_next": chapter_index < (bounds["last_idx"] or chapter_index),
    }


@router.get("/books/{book_ref}/progress")
async def get_progress(
    book_ref: str,
    request: Request,
    db: aiosqlite.Connection = Depends(get_db),
) -> dict[str, Any] | None:
    reader_id = _resolve_reader_id(request)
    book = await _find_book(db, book_ref)
    async with db.execute(
        "SELECT * FROM novel_progress WHERE book_id = ? AND reader_id = ?",
        [book["id"], reader_id],
    ) as c:
        row = await c.fetchone()
    return dict(row) if row else None


@router.post("/books/{book_ref}/progress")
async def save_progress(
    book_ref: str,
    payload: ProgressPayload,
    request: Request,
    db: aiosqlite.Connection = Depends(get_db),
) -> dict[str, Any]:
    if _is_bot_request(request):
        return {"saved": False, "reason": "bot_ignored"}
    reader_id = _resolve_reader_id(request)
    book = await _find_book(db, book_ref)
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    await db.execute(
        """
        INSERT INTO novel_progress (reader_id, book_id, chapter_index, char_offset, updated_at)
        VALUES (?, ?, ?, ?, ?)
        ON CONFLICT(reader_id, book_id) DO UPDATE SET
            chapter_index = excluded.chapter_index,
            char_offset = excluded.char_offset,
            updated_at = excluded.updated_at
        """,
        [reader_id, book["id"], payload.chapter_index, payload.char_offset, now],
    )
    await db.commit()
    return {"saved": True, "reader_id": reader_id, "chapter_index": payload.chapter_index}


@router.get("/jobs")
async def list_jobs(db: aiosqlite.Connection = Depends(get_db)) -> list[dict[str, Any]]:
    sql = """
        SELECT j.*, b.title AS book_title, b.book_id AS tomato_id
        FROM novel_jobs j
        LEFT JOIN novel_books b ON b.id = j.book_id
        ORDER BY j.id DESC
        LIMIT 50
    """
    async with db.execute(sql) as c:
        return [dict(r) for r in await c.fetchall()]


@router.delete("/jobs/failed")
async def clear_failed_jobs(db: aiosqlite.Connection = Depends(get_db)) -> dict[str, Any]:
    cur = await db.execute("DELETE FROM novel_jobs WHERE status = 'failed'")
    await db.commit()
    return {"deleted": cur.rowcount}


# ==================== 管理端操作 ====================

@router.post("/import", dependencies=[Depends(require_admin)])
async def import_local_novel(
    file: UploadFile = File(...),
    title: str | None = Form(None),
    author: str | None = Form(None),
    db: aiosqlite.Connection = Depends(get_db),
) -> dict[str, Any]:
    fname = file.filename or "book.txt"
    ext = Path(fname).suffix.lower()
    if ext not in {".txt", ".epub"}:
        raise HTTPException(status_code=400, detail="仅支持 .txt 和 .epub 格式")
    raw = await file.read()
    if not raw:
        raise HTTPException(status_code=400, detail="文件内容为空")

    book_key = f"local_{uuid.uuid4().hex[:12]}"
    rel_path = f"imports/{book_key}{ext}"
    target = get_settings().novel_save_path / rel_path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(raw)

    book_title = (title or "").strip() or Path(fname).stem
    book_author = (author or "").strip() or "本地导入"
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cur = await db.execute(
        """
        INSERT INTO novel_books
            (book_id, title, author, status, download_status, file_path, file_format, created_at, updated_at)
        VALUES (?, ?, ?, 2, 'downloading', ?, ?, ?, ?)
        """,
        [book_key, book_title, book_author, rel_path, ext.lstrip("."), now, now],
    )
    db_book_id = int(cur.lastrowid)
    count = await novel_service.replace_chapters(db, db_book_id, raw, ext.lstrip("."))
    return {"id": db_book_id, "book_id": book_key, "title": book_title, "chapters_count": count}


@router.post("/books/{book_ref}/reparse", dependencies=[Depends(require_admin)])
async def reparse_book(book_ref: str, db: aiosqlite.Connection = Depends(get_db)) -> dict[str, Any]:
    book = await _find_book(db, book_ref)
    rel = str(book["file_path"] or "")
    if not rel:
        raise HTTPException(status_code=400, detail="该书籍没有本地文件路径")
    full = get_settings().novel_save_path / rel
    if not full.exists():
        raise HTTPException(status_code=404, detail=f"本地文件不存在: {rel}")
    count = await novel_service.replace_chapters(
        db, int(book["id"]), full.read_bytes(), str(book["file_format"] or "txt")
    )
    return {"reparsed": True, "chapters_count": count}


@router.put("/books/{book_ref}/info", dependencies=[Depends(require_admin)])
async def update_book_info(
    book_ref: str,
    payload: BookInfoPayload,
    db: aiosqlite.Connection = Depends(get_db),
) -> dict[str, Any]:
    book = await _find_book(db, book_ref)
    await db.execute(
        "UPDATE novel_books SET title = ?, author = ?, status = COALESCE(?, status), updated_at = ? WHERE id = ?",
        [
            payload.title.strip(),
            payload.author.strip(),
            payload.status,
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            book["id"],
        ],
    )
    await db.commit()
    return {"updated": True, "book_id": book["book_id"]}


@router.delete("/books/{book_ref}", dependencies=[Depends(require_admin)])
async def delete_book(book_ref: str, db: aiosqlite.Connection = Depends(get_db)) -> dict[str, Any]:
    book = await _find_book(db, book_ref)
    await db.execute("DELETE FROM novel_books WHERE id = ?", [book["id"]])
    await db.commit()
    return {"deleted": True, "book_id": book["book_id"]}
