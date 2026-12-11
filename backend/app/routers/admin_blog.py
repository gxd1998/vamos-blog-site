from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any

import aiosqlite
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from pydantic import BaseModel, Field

from app.db import get_db
from app.deps import require_admin
from app.services.markdown_import import generate_summary, parse_markdown, slugify, store_image

router = APIRouter(
    prefix="/api/admin",
    tags=["admin"],
    dependencies=[Depends(require_admin)],
)


class ArticlePayload(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    summary: str = ""
    content: str = ""
    cover_url: str = ""
    category_id: int | None = None
    tag_ids: list[int] = Field(default_factory=list)
    is_top: int = 0
    status: int = 1
    is_visible: int = 1


class CategoryPayload(BaseModel):
    name: str = Field(..., min_length=1, max_length=50)
    slug: str | None = None
    sort_order: int = 0


class TagPayload(BaseModel):
    name: str = Field(..., min_length=1, max_length=50)
    slug: str | None = None


async def _sync_article_tags(db: aiosqlite.Connection, article_id: int, tag_ids: list[int]) -> None:
    await db.execute("DELETE FROM article_tags WHERE article_id = ?", [article_id])
    for tid in dict.fromkeys(tag_ids):
        await db.execute(
            "INSERT OR IGNORE INTO article_tags (article_id, tag_id) VALUES (?, ?)",
            [article_id, tid],
        )


async def _get_or_create_category(db: aiosqlite.Connection, name: str) -> int | None:
    clean = name.strip()
    if not clean:
        return None
    async with db.execute("SELECT id FROM categories WHERE name = ?", [clean]) as c:
        row = await c.fetchone()
        if row:
            return int(row["id"])
    slug = slugify(clean)
    async with db.execute("SELECT id FROM categories WHERE slug = ?", [slug]) as c:
        if await c.fetchone():
            slug = f"{slug}-{int(datetime.now().timestamp()) % 10000}"
    cur = await db.execute(
        "INSERT INTO categories (name, slug, sort_order) VALUES (?, ?, 0)",
        [clean, slug],
    )
    return int(cur.lastrowid)


async def _get_or_create_tag(db: aiosqlite.Connection, name: str) -> int:
    clean = name.strip()
    async with db.execute("SELECT id FROM tags WHERE name = ?", [clean]) as c:
        row = await c.fetchone()
        if row:
            return int(row["id"])
    slug = slugify(clean)
    async with db.execute("SELECT id FROM tags WHERE slug = ?", [slug]) as c:
        if await c.fetchone():
            slug = f"{slug}-{int(datetime.now().timestamp()) % 10000}"
    cur = await db.execute("INSERT INTO tags (name, slug) VALUES (?, ?)", [clean, slug])
    return int(cur.lastrowid)


@router.get("/articles")
async def admin_list_articles(db: aiosqlite.Connection = Depends(get_db)) -> list[dict[str, Any]]:
    sql = """
        SELECT a.id, a.title, a.summary, a.cover_url, a.category_id,
               c.name AS category_name, a.is_top, a.status, a.is_visible,
               a.view_count, a.like_count, a.created_at, a.updated_at
        FROM articles a
        LEFT JOIN categories c ON c.id = a.category_id
        ORDER BY a.is_top DESC, a.updated_at DESC, a.id DESC
    """
    async with db.execute(sql) as cursor:
        rows = await cursor.fetchall()

    items = [dict(r) for r in rows]
    for item in items:
        async with db.execute(
            "SELECT t.id, t.name, t.slug FROM article_tags at JOIN tags t ON t.id = at.tag_id WHERE at.article_id = ?",
            [item["id"]],
        ) as c:
            item["tags"] = [dict(tr) for tr in await c.fetchall()]
    return items


@router.get("/articles/{article_id}")
async def admin_get_article(article_id: int, db: aiosqlite.Connection = Depends(get_db)) -> dict[str, Any]:
    async with db.execute("SELECT * FROM articles WHERE id = ?", [article_id]) as c:
        row = await c.fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="文章不存在")
    article = dict(row)
    async with db.execute("SELECT tag_id FROM article_tags WHERE article_id = ?", [article_id]) as c:
        article["tag_ids"] = [r["tag_id"] for r in await c.fetchall()]
    return article


@router.post("/articles")
async def admin_create_article(
    payload: ArticlePayload,
    db: aiosqlite.Connection = Depends(get_db),
) -> dict[str, Any]:
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    summary = payload.summary.strip() or generate_summary(payload.content)
    cur = await db.execute(
        """
        INSERT INTO articles (title, summary, content, cover_url, category_id, is_top, status, is_visible, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        [
            payload.title.strip(),
            summary,
            payload.content,
            payload.cover_url.strip(),
            payload.category_id,
            payload.is_top,
            payload.status,
            payload.is_visible,
            now,
            now,
        ],
    )
    article_id = int(cur.lastrowid)
    await _sync_article_tags(db, article_id, payload.tag_ids)
    await db.commit()
    return {"id": article_id, "title": payload.title.strip()}


@router.put("/articles/{article_id}")
async def admin_update_article(
    article_id: int,
    payload: ArticlePayload,
    db: aiosqlite.Connection = Depends(get_db),
) -> dict[str, Any]:
    async with db.execute("SELECT id FROM articles WHERE id = ?", [article_id]) as c:
        if await c.fetchone() is None:
            raise HTTPException(status_code=404, detail="文章不存在")

    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    summary = payload.summary.strip() or generate_summary(payload.content)
    await db.execute(
        """
        UPDATE articles
        SET title = ?, summary = ?, content = ?, cover_url = ?, category_id = ?,
            is_top = ?, status = ?, is_visible = ?, updated_at = ?
        WHERE id = ?
        """,
        [
            payload.title.strip(),
            summary,
            payload.content,
            payload.cover_url.strip(),
            payload.category_id,
            payload.is_top,
            payload.status,
            payload.is_visible,
            now,
            article_id,
        ],
    )
    await _sync_article_tags(db, article_id, payload.tag_ids)
    await db.commit()
    return {"id": article_id, "title": payload.title.strip()}


@router.delete("/articles/{article_id}")
async def admin_delete_article(article_id: int, db: aiosqlite.Connection = Depends(get_db)) -> dict[str, Any]:
    await db.execute("DELETE FROM articles WHERE id = ?", [article_id])
    await db.commit()
    return {"deleted": True, "id": article_id}


@router.post("/import/markdown")
async def import_markdown_files(
    files: list[UploadFile] = File(...),
    category_id: int | None = Form(None),
    is_visible: int = Form(1),
    overwrite_by_title: bool = Form(True),
    db: aiosqlite.Connection = Depends(get_db),
) -> dict[str, Any]:
    """本地写作优先：支持拖拽批量导入 .md 文件，自动解析 Frontmatter 与同名更新。"""
    results: list[dict[str, Any]] = []
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    for uf in files:
        fname = uf.filename or "untitled.md"
        if not fname.lower().endswith(".md"):
            results.append({"filename": fname, "ok": False, "error": "仅支持 .md 文件"})
            continue

        raw_bytes = await uf.read()
        if len(raw_bytes) > 10 * 1024 * 1024:
            results.append({"filename": fname, "ok": False, "error": "单文件超过 10MB 限制"})
            continue

        try:
            raw_text = raw_bytes.decode("utf-8")
        except UnicodeDecodeError:
            raw_text = raw_bytes.decode("gb18030", errors="replace")

        parsed = parse_markdown(raw_text, fallback_title=Path(fname).stem)

        resolved_category_id = category_id
        if parsed.category_name:
            resolved_category_id = await _get_or_create_category(db, parsed.category_name)

        tag_ids = [await _get_or_create_tag(db, t) for t in parsed.tags]

        async with db.execute("SELECT id FROM articles WHERE title = ?", [parsed.title]) as c:
            existing = await c.fetchone()

        if existing and overwrite_by_title:
            aid = int(existing["id"])
            await db.execute(
                """
                UPDATE articles
                SET summary = ?, content = ?, cover_url = COALESCE(NULLIF(?, ''), cover_url),
                    category_id = COALESCE(?, category_id), is_top = ?, status = ?,
                    is_visible = ?, updated_at = ?
                WHERE id = ?
                """,
                [
                    parsed.summary,
                    parsed.content,
                    parsed.cover_url,
                    resolved_category_id,
                    parsed.is_top,
                    parsed.status,
                    is_visible if parsed.is_visible == 1 else parsed.is_visible,
                    now,
                    aid,
                ],
            )
            if tag_ids:
                await _sync_article_tags(db, aid, tag_ids)
            results.append({"filename": fname, "ok": True, "action": "updated", "id": aid, "title": parsed.title})
        elif existing:
            results.append({"filename": fname, "ok": False, "error": f"标题已存在：{parsed.title}"})
        else:
            cur = await db.execute(
                """
                INSERT INTO articles (title, summary, content, cover_url, category_id, is_top, status, is_visible, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    parsed.title,
                    parsed.summary,
                    parsed.content,
                    parsed.cover_url,
                    resolved_category_id,
                    parsed.is_top,
                    parsed.status,
                    is_visible if parsed.is_visible == 1 else parsed.is_visible,
                    parsed.created_at or now,
                    now,
                ],
            )
            aid = int(cur.lastrowid)
            if tag_ids:
                await _sync_article_tags(db, aid, tag_ids)
            results.append({"filename": fname, "ok": True, "action": "created", "id": aid, "title": parsed.title})

    await db.commit()
    return {"results": results}


@router.post("/upload/image")
async def upload_image(file: UploadFile = File(...)) -> dict[str, str]:
    data = await file.read()
    if not data:
        raise HTTPException(status_code=400, detail="上传文件为空")
    if len(data) > 15 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="图片不能超过 15MB")
    url = await store_image(data, file.filename or "image.png")
    return {"url": url}


@router.post("/categories")
async def create_category(
    payload: CategoryPayload, db: aiosqlite.Connection = Depends(get_db)
) -> dict[str, Any]:
    slug = (payload.slug or "").strip() or slugify(payload.name)
    try:
        cur = await db.execute(
            "INSERT INTO categories (name, slug, sort_order) VALUES (?, ?, ?)",
            [payload.name.strip(), slug, payload.sort_order],
        )
        await db.commit()
    except aiosqlite.IntegrityError as exc:
        raise HTTPException(status_code=400, detail="分类别名已存在") from exc
    return {"id": int(cur.lastrowid), "name": payload.name.strip(), "slug": slug, "sort_order": payload.sort_order}


@router.put("/categories/{cat_id}")
async def update_category(
    cat_id: int, payload: CategoryPayload, db: aiosqlite.Connection = Depends(get_db)
) -> dict[str, Any]:
    slug = (payload.slug or "").strip() or slugify(payload.name)
    await db.execute(
        "UPDATE categories SET name = ?, slug = ?, sort_order = ? WHERE id = ?",
        [payload.name.strip(), slug, payload.sort_order, cat_id],
    )
    await db.commit()
    return {"id": cat_id, "name": payload.name.strip(), "slug": slug, "sort_order": payload.sort_order}


@router.delete("/categories/{cat_id}")
async def delete_category(cat_id: int, db: aiosqlite.Connection = Depends(get_db)) -> dict[str, Any]:
    await db.execute("DELETE FROM categories WHERE id = ?", [cat_id])
    await db.commit()
    return {"deleted": True, "id": cat_id}


@router.post("/tags")
async def create_tag(payload: TagPayload, db: aiosqlite.Connection = Depends(get_db)) -> dict[str, Any]:
    slug = (payload.slug or "").strip() or slugify(payload.name)
    try:
        cur = await db.execute(
            "INSERT INTO tags (name, slug) VALUES (?, ?)", [payload.name.strip(), slug]
        )
        await db.commit()
    except aiosqlite.IntegrityError as exc:
        raise HTTPException(status_code=400, detail="标签别名已存在") from exc
    return {"id": int(cur.lastrowid), "name": payload.name.strip(), "slug": slug}


@router.delete("/tags/{tag_id}")
async def delete_tag(tag_id: int, db: aiosqlite.Connection = Depends(get_db)) -> dict[str, Any]:
    await db.execute("DELETE FROM tags WHERE id = ?", [tag_id])
    await db.commit()
    return {"deleted": True, "id": tag_id}
