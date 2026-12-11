from __future__ import annotations

import random
from typing import Any

import aiosqlite
from fastapi import APIRouter, Depends, HTTPException, Query, Request

from app.db import get_db
from app.deps import get_client_ip, is_admin_request

router = APIRouter(prefix="/api/blog", tags=["blog"])

CURATED_POEMS = [
    {
        "title": "和子由渑池怀旧",
        "dynasty": "宋",
        "author": "苏轼",
        "lines": ["人生到处知何似，应似飞鸿踏雪泥。", "泥上偶然留指爪，鸿飞那复计东西。"],
    },
    {
        "title": "终南别业",
        "dynasty": "唐",
        "author": "王维",
        "lines": ["行到水穷处，坐看云起时。", "偶然值林叟，谈笑无还期。"],
    },
    {
        "title": "定风波·莫听穿林打叶声",
        "dynasty": "宋",
        "author": "苏轼",
        "lines": ["竹杖芒鞋轻胜马，谁怕？一蓑烟雨任平生。", "回首向来萧瑟处，归去，也无风雨也无晴。"],
    },
    {
        "title": "临江仙·夜归临皋",
        "dynasty": "宋",
        "author": "苏轼",
        "lines": ["夜阑风静縠纹平，", "小舟从此逝，江海寄余生。"],
    },
    {
        "title": "饮酒·其五",
        "dynasty": "晋",
        "author": "陶渊明",
        "lines": ["采菊东篱下，悠然见南山。", "山气日夕佳，飞鸟相与还。"],
    },
    {
        "title": "竹里馆",
        "dynasty": "唐",
        "author": "王维",
        "lines": ["独坐幽篁里，弹琴复长啸。", "深林人不知，明月来相照。"],
    },
    {
        "title": "观书有感",
        "dynasty": "宋",
        "author": "朱熹",
        "lines": ["半亩方塘一鉴开，天光云影共徘徊。", "问渠那得清如许？为有源头活水来。"],
    },
    {
        "title": "青玉案·元夕",
        "dynasty": "宋",
        "author": "辛弃疾",
        "lines": ["众里寻他千百度。", "蓦然回首，那人却在，灯火阑珊处。"],
    },
    {
        "title": "渔歌子",
        "dynasty": "唐",
        "author": "张志和",
        "lines": ["西塞山前白鹭飞，桃花流水鳜鱼肥。", "青箬笠，绿蓑衣，斜风细雨不须归。"],
    },
    {
        "title": "江雪",
        "dynasty": "唐",
        "author": "柳宗元",
        "lines": ["千山鸟飞绝，万径人踪灭。", "孤舟蓑笠翁，独钓寒江雪。"],
    },
    {
        "title": "山居秋暝",
        "dynasty": "唐",
        "author": "王维",
        "lines": ["明月松间照，清泉石上流。", "竹喧归浣女，莲动下渔舟。"],
    },
    {
        "title": "鹧鸪天·西都作",
        "dynasty": "宋",
        "author": "朱敦儒",
        "lines": ["我是清都山水郎，天教分付与疏狂。", "曾批给雨支风券，累上留云借月章。"],
    },
]


async def _fetch_tags_map(db: aiosqlite.Connection, article_ids: list[int]) -> dict[int, list[dict[str, Any]]]:
    if not article_ids:
        return {}
    placeholders = ",".join("?" for _ in article_ids)
    sql = f"""
        SELECT at.article_id, t.id, t.name, t.slug
        FROM article_tags at
        JOIN tags t ON t.id = at.tag_id
        WHERE at.article_id IN ({placeholders})
        ORDER BY t.id
    """
    result: dict[int, list[dict[str, Any]]] = {aid: [] for aid in article_ids}
    async with db.execute(sql, article_ids) as cursor:
        async for row in cursor:
            result[row["article_id"]].append(
                {"id": row["id"], "name": row["name"], "slug": row["slug"]}
            )
    return result


def _estimate_read_minutes(content: str) -> int:
    chars = len(content.strip())
    return max(1, round(chars / 420))


@router.get("/poem")
async def random_poem(exclude: int | None = None) -> dict[str, Any]:
    indices = [i for i in range(len(CURATED_POEMS)) if i != exclude]
    idx = random.choice(indices) if indices else 0
    return {"index": idx, **CURATED_POEMS[idx]}


@router.get("/stats")
async def blog_stats(request: Request, db: aiosqlite.Connection = Depends(get_db)) -> dict[str, Any]:
    admin = is_admin_request(request)
    where = "1=1" if admin else "status = 1 AND is_visible = 1"

    async with db.execute(f"SELECT COUNT(*) AS cnt, COALESCE(SUM(view_count), 0) AS views FROM articles WHERE {where}") as c:
        row = await c.fetchone()
        article_count = row["cnt"]
        total_views = row["views"]

    async with db.execute("SELECT COUNT(*) AS cnt FROM categories") as c:
        cat_count = (await c.fetchone())["cnt"]

    async with db.execute("SELECT COUNT(*) AS cnt FROM tags") as c:
        tag_count = (await c.fetchone())["cnt"]

    return {
        "articles": article_count,
        "categories": cat_count,
        "tags": tag_count,
        "views": total_views,
    }


@router.get("/categories")
async def list_categories(request: Request, db: aiosqlite.Connection = Depends(get_db)) -> list[dict[str, Any]]:
    admin = is_admin_request(request)
    cond = "a.category_id = c.id" if admin else "a.category_id = c.id AND a.status = 1 AND a.is_visible = 1"
    sql = f"""
        SELECT c.id, c.name, c.slug, c.sort_order, COUNT(a.id) AS article_count
        FROM categories c
        LEFT JOIN articles a ON {cond}
        GROUP BY c.id
        ORDER BY c.sort_order ASC, c.id ASC
    """
    async with db.execute(sql) as cursor:
        rows = await cursor.fetchall()
    return [dict(r) for r in rows]


@router.get("/tags")
async def list_tags(request: Request, db: aiosqlite.Connection = Depends(get_db)) -> list[dict[str, Any]]:
    admin = is_admin_request(request)
    cond = "a.id = at.article_id" if admin else "a.id = at.article_id AND a.status = 1 AND a.is_visible = 1"
    sql = f"""
        SELECT t.id, t.name, t.slug, COUNT(a.id) AS article_count
        FROM tags t
        LEFT JOIN article_tags at ON at.tag_id = t.id
        LEFT JOIN articles a ON {cond}
        GROUP BY t.id
        ORDER BY article_count DESC, t.id ASC
    """
    async with db.execute(sql) as cursor:
        rows = await cursor.fetchall()
    return [dict(r) for r in rows]


@router.get("/articles")
async def list_articles(
    request: Request,
    page: int = Query(1, ge=1),
    page_size: int = Query(12, ge=1, le=100),
    category_id: int | None = None,
    tag_slug: str | None = None,
    keyword: str | None = None,
    sort: str = Query("latest", pattern="^(latest|hot)$"),
    db: aiosqlite.Connection = Depends(get_db),
) -> dict[str, Any]:
    admin = is_admin_request(request)
    conditions: list[str] = []
    params: list[Any] = []

    if not admin:
        conditions.append("a.status = 1 AND a.is_visible = 1")
    if category_id is not None:
        conditions.append("a.category_id = ?")
        params.append(category_id)
    if tag_slug:
        conditions.append(
            "EXISTS (SELECT 1 FROM article_tags at JOIN tags t ON t.id = at.tag_id WHERE at.article_id = a.id AND t.slug = ?)"
        )
        params.append(tag_slug)
    if keyword and keyword.strip():
        kw = f"%{keyword.strip()}%"
        conditions.append("(a.title LIKE ? OR a.summary LIKE ? OR a.content LIKE ?)")
        params.extend([kw, kw, kw])

    where_sql = f"WHERE {' AND '.join(conditions)}" if conditions else ""
    order_sql = (
        "ORDER BY a.view_count DESC, a.created_at DESC"
        if sort == "hot"
        else "ORDER BY a.is_top DESC, a.created_at DESC, a.id DESC"
    )

    async with db.execute(f"SELECT COUNT(*) AS cnt FROM articles a {where_sql}", params) as cursor:
        total = (await cursor.fetchone())["cnt"]

    offset = (page - 1) * page_size
    sql = f"""
        SELECT a.id, a.title, a.summary, a.cover_url, a.category_id,
               c.name AS category_name, c.slug AS category_slug,
               a.is_top, a.status, a.is_visible, a.view_count, a.like_count,
               LENGTH(a.content) AS content_len,
               a.created_at, a.updated_at
        FROM articles a
        LEFT JOIN categories c ON c.id = a.category_id
        {where_sql}
        {order_sql}
        LIMIT ? OFFSET ?
    """
    async with db.execute(sql, [*params, page_size, offset]) as cursor:
        rows = await cursor.fetchall()

    ids = [r["id"] for r in rows]
    tags_map = await _fetch_tags_map(db, ids)

    items = []
    for r in rows:
        d = dict(r)
        content_len = d.pop("content_len", 0) or 0
        d["read_minutes"] = max(1, round(content_len / 420))
        d["tags"] = tags_map.get(r["id"], [])
        items.append(d)

    return {
        "items": items,
        "total": total,
        "page": page,
        "page_size": page_size,
    }


@router.get("/articles/{article_id}")
async def get_article(
    article_id: int,
    request: Request,
    db: aiosqlite.Connection = Depends(get_db),
) -> dict[str, Any]:
    admin = is_admin_request(request)
    cond = "a.id = ?" if admin else "a.id = ? AND a.status = 1 AND a.is_visible = 1"

    sql = f"""
        SELECT a.*, c.name AS category_name, c.slug AS category_slug
        FROM articles a
        LEFT JOIN categories c ON c.id = a.category_id
        WHERE {cond}
    """
    async with db.execute(sql, [article_id]) as cursor:
        row = await cursor.fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="文章不存在或暂未公开")

    await db.execute("UPDATE articles SET view_count = view_count + 1 WHERE id = ?", [article_id])
    await db.commit()

    article = dict(row)
    article["view_count"] = (article.get("view_count") or 0) + 1
    article["read_minutes"] = _estimate_read_minutes(article.get("content", ""))
    article["tags"] = (await _fetch_tags_map(db, [article_id])).get(article_id, [])

    ip = get_client_ip(request)
    async with db.execute(
        "SELECT 1 FROM article_likes WHERE article_id = ? AND ip = ?", [article_id, ip]
    ) as c:
        article["liked"] = (await c.fetchone()) is not None

    # 上一篇 / 下一篇
    vis = "" if admin else "AND status = 1 AND is_visible = 1"
    async with db.execute(
        f"SELECT id, title FROM articles WHERE created_at > ? {vis} ORDER BY created_at ASC, id ASC LIMIT 1",
        [article["created_at"]],
    ) as c:
        prev_row = await c.fetchone()
    async with db.execute(
        f"SELECT id, title FROM articles WHERE created_at < ? {vis} ORDER BY created_at DESC, id DESC LIMIT 1",
        [article["created_at"]],
    ) as c:
        next_row = await c.fetchone()

    article["prev"] = dict(prev_row) if prev_row else None
    article["next"] = dict(next_row) if next_row else None
    return article


@router.post("/articles/{article_id}/like")
async def toggle_like(
    article_id: int,
    request: Request,
    db: aiosqlite.Connection = Depends(get_db),
) -> dict[str, Any]:
    async with db.execute("SELECT id, like_count FROM articles WHERE id = ?", [article_id]) as c:
        row = await c.fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="文章不存在")

    ip = get_client_ip(request)
    async with db.execute(
        "SELECT 1 FROM article_likes WHERE article_id = ? AND ip = ?", [article_id, ip]
    ) as c:
        exists = (await c.fetchone()) is not None

    if exists:
        await db.execute("DELETE FROM article_likes WHERE article_id = ? AND ip = ?", [article_id, ip])
        await db.execute(
            "UPDATE articles SET like_count = MAX(0, like_count - 1) WHERE id = ?", [article_id]
        )
        liked = False
    else:
        await db.execute(
            "INSERT INTO article_likes (article_id, ip) VALUES (?, ?)", [article_id, ip]
        )
        await db.execute("UPDATE articles SET like_count = like_count + 1 WHERE id = ?", [article_id])
        liked = True

    await db.commit()
    async with db.execute("SELECT like_count FROM articles WHERE id = ?", [article_id]) as c:
        like_count = (await c.fetchone())["like_count"]

    return {"liked": liked, "like_count": like_count}


@router.get("/docs/tree")
async def docs_tree(request: Request, db: aiosqlite.Connection = Depends(get_db)) -> list[dict[str, Any]]:
    """文档阅读模式目录树：按分类分组返回所有可读文稿。"""
    admin = is_admin_request(request)
    where = "" if admin else "WHERE a.status = 1 AND a.is_visible = 1"

    sql = f"""
        SELECT a.id, a.title, a.summary, a.category_id,
               COALESCE(c.name, '未归类随笔') AS category_name,
               COALESCE(c.sort_order, 9999) AS category_sort,
               a.is_top, a.is_visible, a.status, a.created_at, a.updated_at
        FROM articles a
        LEFT JOIN categories c ON c.id = a.category_id
        {where}
        ORDER BY category_sort ASC, a.is_top DESC, a.created_at DESC, a.id DESC
    """
    async with db.execute(sql) as cursor:
        rows = await cursor.fetchall()

    groups: dict[str, dict[str, Any]] = {}
    for r in rows:
        key = str(r["category_id"] or "uncategorized")
        if key not in groups:
            groups[key] = {
                "category_id": r["category_id"],
                "category_name": r["category_name"],
                "articles": [],
            }
        groups[key]["articles"].append(
            {
                "id": r["id"],
                "title": r["title"],
                "summary": r["summary"],
                "is_top": r["is_top"],
                "is_visible": r["is_visible"],
                "status": r["status"],
                "created_at": r["created_at"],
                "updated_at": r["updated_at"],
            }
        )
    return list(groups.values())


@router.get("/archive")
async def blog_archive(request: Request, db: aiosqlite.Connection = Depends(get_db)) -> list[dict[str, Any]]:
    admin = is_admin_request(request)
    where = "" if admin else "WHERE a.status = 1 AND a.is_visible = 1"

    sql = f"""
        SELECT a.id, a.title, a.category_id, c.name AS category_name,
               a.view_count, a.created_at, a.is_visible, a.status
        FROM articles a
        LEFT JOIN categories c ON c.id = a.category_id
        {where}
        ORDER BY a.created_at DESC, a.id DESC
    """
    async with db.execute(sql) as cursor:
        rows = await cursor.fetchall()

    years: dict[str, list[dict[str, Any]]] = {}
    for r in rows:
        year = (r["created_at"] or "未知")[:4]
        years.setdefault(year, []).append(dict(r))

    return [{"year": y, "articles": items} for y, items in years.items()]
