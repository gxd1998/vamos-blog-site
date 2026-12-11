from __future__ import annotations

import io
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any

import aiosqlite
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from PIL import Image

from app.config import get_settings
from app.db import get_db
from app.deps import require_admin

router = APIRouter(tags=["chronicle"])

VALID_CATEGORIES = {"game", "anime", "movie", "book"}
VALID_STATUSES = {"want", "doing", "done"}


def _save_poster(raw: bytes, filename: str) -> str:
    settings = get_settings()
    target_dir = settings.upload_path / "chronicle"
    target_dir.mkdir(parents=True, exist_ok=True)
    stem = f"poster_{uuid.uuid4().hex[:10]}"
    try:
        img = Image.open(io.BytesIO(raw))
        if img.mode not in ("RGB", "RGBA"):
            img = img.convert("RGB")
        img.thumbnail((800, 1200))
        out = target_dir / f"{stem}.webp"
        img.save(out, format="WEBP", quality=84, method=4)
        return f"/uploads/chronicle/{out.name}"
    except Exception:
        ext = Path(filename).suffix.lower() or ".jpg"
        out = target_dir / f"{stem}{ext}"
        out.write_bytes(raw)
        return f"/uploads/chronicle/{out.name}"


def _remove_poster(url: str) -> None:
    if not url or not url.startswith("/uploads/chronicle/"):
        return
    rel = url.removeprefix("/uploads/")
    root = get_settings().upload_path.resolve()
    target = (root / rel).resolve()
    try:
        target.relative_to(root)
        if target.is_file():
            target.unlink()
    except Exception:
        pass


@router.get("/api/chronicle")
async def list_chronicle(
    category: str | None = None,
    status: str | None = None,
    keyword: str | None = None,
    db: aiosqlite.Connection = Depends(get_db),
) -> dict[str, Any]:
    conds: list[str] = []
    params: list[Any] = []
    if category and category in VALID_CATEGORIES:
        conds.append("category = ?")
        params.append(category)
    if status and status in VALID_STATUSES:
        conds.append("status = ?")
        params.append(status)
    if keyword and keyword.strip():
        kw = f"%{keyword.strip()}%"
        conds.append("(title LIKE ? OR creator LIKE ? OR review LIKE ?)")
        params.extend([kw, kw, kw])

    where_sql = f"WHERE {' AND '.join(conds)}" if conds else ""
    sql = f"""
        SELECT * FROM chronicle_items
        {where_sql}
        ORDER BY CASE status WHEN 'doing' THEN 0 WHEN 'done' THEN 1 ELSE 2 END,
                 COALESCE(NULLIF(finished_at, ''), substr(created_at, 1, 10)) DESC,
                 id DESC
    """
    async with db.execute(sql, params) as c:
        items = [dict(r) for r in await c.fetchall()]

    async with db.execute(
        "SELECT category, status, COUNT(*) AS cnt FROM chronicle_items GROUP BY category, status"
    ) as c:
        stat_rows = await c.fetchall()

    by_category: dict[str, int] = {k: 0 for k in VALID_CATEGORIES}
    by_status: dict[str, int] = {k: 0 for k in VALID_STATUSES}
    total = 0
    for r in stat_rows:
        cnt = int(r["cnt"])
        total += cnt
        if r["category"] in by_category:
            by_category[r["category"]] += cnt
        if r["status"] in by_status:
            by_status[r["status"]] += cnt

    return {
        "items": items,
        "stats": {"total": total, "by_category": by_category, "by_status": by_status},
    }


@router.post("/api/admin/chronicle", dependencies=[Depends(require_admin)])
async def create_chronicle_item(
    title: str = Form(...),
    category: str = Form("game"),
    status: str = Form("done"),
    rating: int = Form(5),
    creator: str = Form(""),
    review: str = Form(""),
    finished_at: str = Form(""),
    cover_url: str = Form(""),
    cover_file: UploadFile | None = File(None),
    db: aiosqlite.Connection = Depends(get_db),
) -> dict[str, Any]:
    clean_title = title.strip()
    if not clean_title:
        raise HTTPException(status_code=400, detail="作品名称不能为空")

    cat = category if category in VALID_CATEGORIES else "game"
    st = status if status in VALID_STATUSES else "done"
    rat = max(0, min(5, int(rating)))
    final_cover = cover_url.strip()
    if cover_file and cover_file.filename:
        raw = await cover_file.read()
        if raw:
            final_cover = _save_poster(raw, cover_file.filename)

    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    fin = finished_at.strip() or (now[:10] if st == "done" else "")
    cur = await db.execute(
        """
        INSERT INTO chronicle_items
            (title, category, status, rating, cover_url, creator, review, finished_at, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        [clean_title, cat, st, rat, final_cover, creator.strip(), review.strip(), fin, now, now],
    )
    await db.commit()
    async with db.execute("SELECT * FROM chronicle_items WHERE id = ?", [cur.lastrowid]) as c:
        return dict(await c.fetchone())


@router.put("/api/admin/chronicle/{item_id}", dependencies=[Depends(require_admin)])
async def update_chronicle_item(
    item_id: int,
    title: str = Form(...),
    category: str = Form("game"),
    status: str = Form("done"),
    rating: int = Form(5),
    creator: str = Form(""),
    review: str = Form(""),
    finished_at: str = Form(""),
    cover_url: str = Form(""),
    cover_file: UploadFile | None = File(None),
    db: aiosqlite.Connection = Depends(get_db),
) -> dict[str, Any]:
    async with db.execute("SELECT * FROM chronicle_items WHERE id = ?", [item_id]) as c:
        row = await c.fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="记录不存在")

    final_cover = cover_url.strip() if cover_url.strip() else row["cover_url"]
    if cover_file and cover_file.filename:
        raw = await cover_file.read()
        if raw:
            _remove_poster(row["cover_url"])
            final_cover = _save_poster(raw, cover_file.filename)

    cat = category if category in VALID_CATEGORIES else row["category"]
    st = status if status in VALID_STATUSES else row["status"]
    rat = max(0, min(5, int(rating)))
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    await db.execute(
        """
        UPDATE chronicle_items
        SET title = ?, category = ?, status = ?, rating = ?, cover_url = ?,
            creator = ?, review = ?, finished_at = ?, updated_at = ?
        WHERE id = ?
        """,
        [
            title.strip() or row["title"],
            cat,
            st,
            rat,
            final_cover,
            creator.strip(),
            review.strip(),
            finished_at.strip(),
            now,
            item_id,
        ],
    )
    await db.commit()
    async with db.execute("SELECT * FROM chronicle_items WHERE id = ?", [item_id]) as c:
        return dict(await c.fetchone())


@router.delete("/api/admin/chronicle/{item_id}", dependencies=[Depends(require_admin)])
async def delete_chronicle_item(
    item_id: int, db: aiosqlite.Connection = Depends(get_db)
) -> dict[str, Any]:
    async with db.execute("SELECT cover_url FROM chronicle_items WHERE id = ?", [item_id]) as c:
        row = await c.fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="记录不存在")
    _remove_poster(row["cover_url"])
    await db.execute("DELETE FROM chronicle_items WHERE id = ?", [item_id])
    await db.commit()
    return {"deleted": True, "id": item_id}
