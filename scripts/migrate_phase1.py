#!/usr/bin/env python3
"""从 MySQL 导出的 NDJSON 文件无损导入一期博客数据至 SQLite (vamos.db)。"""
from __future__ import annotations

import json
import sqlite3
import sys
from pathlib import Path

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS categories (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT    NOT NULL,
    slug        TEXT    NOT NULL UNIQUE,
    sort_order  INTEGER NOT NULL DEFAULT 0,
    created_at  TEXT    NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE TABLE IF NOT EXISTS tags (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT    NOT NULL,
    slug        TEXT    NOT NULL UNIQUE,
    created_at  TEXT    NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE TABLE IF NOT EXISTS articles (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    title       TEXT    NOT NULL,
    summary     TEXT    NOT NULL DEFAULT '',
    content     TEXT    NOT NULL DEFAULT '',
    cover_url   TEXT    NOT NULL DEFAULT '',
    category_id INTEGER REFERENCES categories(id) ON DELETE SET NULL,
    is_top      INTEGER NOT NULL DEFAULT 0,
    status      INTEGER NOT NULL DEFAULT 1,
    is_visible  INTEGER NOT NULL DEFAULT 1,
    view_count  INTEGER NOT NULL DEFAULT 0,
    like_count  INTEGER NOT NULL DEFAULT 0,
    created_at  TEXT    NOT NULL DEFAULT (datetime('now', 'localtime')),
    updated_at  TEXT    NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE TABLE IF NOT EXISTS article_tags (
    article_id  INTEGER NOT NULL REFERENCES articles(id) ON DELETE CASCADE,
    tag_id      INTEGER NOT NULL REFERENCES tags(id) ON DELETE CASCADE,
    PRIMARY KEY (article_id, tag_id)
);

CREATE TABLE IF NOT EXISTS article_likes (
    article_id  INTEGER NOT NULL REFERENCES articles(id) ON DELETE CASCADE,
    ip          TEXT    NOT NULL,
    created_at  TEXT    NOT NULL DEFAULT (datetime('now', 'localtime')),
    PRIMARY KEY (article_id, ip)
);

CREATE TABLE IF NOT EXISTS site_settings (
    key         TEXT PRIMARY KEY,
    value       TEXT NOT NULL DEFAULT '',
    updated_at  TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE INDEX IF NOT EXISTS idx_articles_category ON articles(category_id);
CREATE INDEX IF NOT EXISTS idx_articles_status_visible ON articles(status, is_visible);
CREATE INDEX IF NOT EXISTS idx_articles_created ON articles(created_at DESC);
"""


def load_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    rows: list[dict] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line:
            rows.append(json.loads(line))
    return rows


def main() -> None:
    if len(sys.argv) != 3:
        print("Usage: migrate_phase1.py <export_dir> <sqlite_db_path>")
        sys.exit(1)

    export_dir = Path(sys.argv[1])
    db_path = Path(sys.argv[2])
    db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA foreign_keys=ON;")
    conn.executescript(SCHEMA_SQL)

    categories = load_jsonl(export_dir / "categories.jsonl")
    for c in categories:
        conn.execute(
            """
            INSERT OR REPLACE INTO categories (id, name, slug, sort_order, created_at)
            VALUES (?, ?, ?, ?, COALESCE(?, datetime('now', 'localtime')))
            """,
            (c["id"], c["name"], c["slug"], int(c.get("sort_order") or 0), c.get("created_at")),
        )

    tags = load_jsonl(export_dir / "tags.jsonl")
    for t in tags:
        conn.execute(
            """
            INSERT OR REPLACE INTO tags (id, name, slug, created_at)
            VALUES (?, ?, ?, COALESCE(?, datetime('now', 'localtime')))
            """,
            (t["id"], t["name"], t["slug"], t.get("created_at")),
        )

    valid_cat_ids = {c["id"] for c in categories}
    articles = load_jsonl(export_dir / "articles.jsonl")
    for a in articles:
        cat_id = a.get("category_id")
        if cat_id not in valid_cat_ids:
            cat_id = None
        conn.execute(
            """
            INSERT OR REPLACE INTO articles
            (id, title, summary, content, cover_url, category_id, is_top, status, is_visible, view_count, like_count, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, COALESCE(?, datetime('now', 'localtime')), COALESCE(?, COALESCE(?, datetime('now', 'localtime'))))
            """,
            (
                a["id"],
                a["title"],
                a.get("summary") or "",
                a.get("content") or "",
                a.get("cover_url") or "",
                cat_id,
                1 if str(a.get("is_top", "0")) == "1" else 0,
                1 if str(a.get("status", "1")) == "1" else 0,
                1 if str(a.get("is_visible", "1")) == "1" else 0,
                int(a.get("view_count") or 0),
                int(a.get("like_count") or 0),
                a.get("created_at"),
                a.get("updated_at"),
                a.get("created_at"),
            ),
        )

    valid_article_ids = {a["id"] for a in articles}
    valid_tag_ids = {t["id"] for t in tags}
    article_tags = load_jsonl(export_dir / "article_tags.jsonl")
    for at in article_tags:
        if at["article_id"] in valid_article_ids and at["tag_id"] in valid_tag_ids:
            conn.execute(
                "INSERT OR IGNORE INTO article_tags (article_id, tag_id) VALUES (?, ?)",
                (at["article_id"], at["tag_id"]),
            )

    likes = load_jsonl(export_dir / "article_likes.jsonl")
    for lk in likes:
        if lk["article_id"] in valid_article_ids:
            conn.execute(
                """
                INSERT OR IGNORE INTO article_likes (article_id, ip, created_at)
                VALUES (?, ?, COALESCE(?, datetime('now', 'localtime')))
                """,
                (lk["article_id"], lk["ip"], lk.get("created_at")),
            )

    conn.commit()
    conn.close()
    print(
        f"Migrated cleanly -> {db_path}: "
        f"{len(categories)} categories, {len(tags)} tags, "
        f"{len(articles)} articles, {len(article_tags)} article_tags, {len(likes)} likes"
    )


if __name__ == "__main__":
    main()
