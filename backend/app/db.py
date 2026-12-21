from __future__ import annotations

from contextlib import asynccontextmanager
from typing import AsyncIterator

import aiosqlite

from app.config import get_settings

SCHEMA_SQL = """
-- ==================== 一期：博客与文稿 ====================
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

-- ==================== 二期：音乐留声机 ====================
CREATE TABLE IF NOT EXISTS music_playlists (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT    NOT NULL,
    description TEXT    NOT NULL DEFAULT '',
    cover_url   TEXT    NOT NULL DEFAULT '',
    sort_order  INTEGER NOT NULL DEFAULT 0,
    created_at  TEXT    NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE TABLE IF NOT EXISTS music_tracks (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    playlist_id INTEGER NOT NULL REFERENCES music_playlists(id) ON DELETE CASCADE,
    title       TEXT    NOT NULL,
    artist      TEXT    NOT NULL DEFAULT '未知歌手',
    album       TEXT    NOT NULL DEFAULT '',
    cover_url   TEXT    NOT NULL DEFAULT '',
    audio_url   TEXT    NOT NULL,
    lrc_url     TEXT    NOT NULL DEFAULT '',
    mv_url      TEXT    NOT NULL DEFAULT '',
    duration    INTEGER NOT NULL DEFAULT 0,
    sort_order  INTEGER NOT NULL DEFAULT 0,
    created_at  TEXT    NOT NULL DEFAULT (datetime('now', 'localtime'))
);

-- ==================== 二期：藏书阁小说 ====================
CREATE TABLE IF NOT EXISTS novel_books (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    book_id         TEXT    NOT NULL UNIQUE,
    title           TEXT    NOT NULL DEFAULT '',
    author          TEXT    NOT NULL DEFAULT '',
    description     TEXT    NOT NULL DEFAULT '',
    cover_url       TEXT    NOT NULL DEFAULT '',
    category        TEXT    NOT NULL DEFAULT '',
    status          INTEGER NOT NULL DEFAULT 0,  -- 0=未知 1=连载 2=完结
    word_count      INTEGER NOT NULL DEFAULT 0,
    score           REAL    DEFAULT NULL,
    chapters_count  INTEGER NOT NULL DEFAULT 0,
    download_status TEXT    NOT NULL DEFAULT 'none', -- none/downloading/done/failed
    file_path       TEXT    NOT NULL DEFAULT '',
    file_format     TEXT    NOT NULL DEFAULT 'txt',
    created_at      TEXT    NOT NULL DEFAULT (datetime('now', 'localtime')),
    updated_at      TEXT    NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE TABLE IF NOT EXISTS novel_chapters (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    book_id         INTEGER NOT NULL REFERENCES novel_books(id) ON DELETE CASCADE,
    chapter_index   INTEGER NOT NULL,
    title           TEXT    NOT NULL DEFAULT '',
    word_count      INTEGER NOT NULL DEFAULT 0,
    content         TEXT    NOT NULL DEFAULT '',
    UNIQUE(book_id, chapter_index)
);

CREATE TABLE IF NOT EXISTS novel_jobs (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    book_id             INTEGER NOT NULL REFERENCES novel_books(id) ON DELETE CASCADE,
    downloader_job_id   INTEGER DEFAULT NULL,
    status              TEXT    NOT NULL DEFAULT 'queued', -- queued/running/done/failed/canceled
    progress_percent    INTEGER NOT NULL DEFAULT 0,
    message             TEXT    NOT NULL DEFAULT '',
    created_at          TEXT    NOT NULL DEFAULT (datetime('now', 'localtime')),
    updated_at          TEXT    NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE TABLE IF NOT EXISTS novel_progress (
    reader_id       TEXT    NOT NULL DEFAULT 'owner',
    book_id         INTEGER NOT NULL REFERENCES novel_books(id) ON DELETE CASCADE,
    chapter_index   INTEGER NOT NULL DEFAULT 1,
    char_offset     INTEGER NOT NULL DEFAULT 0,
    updated_at      TEXT    NOT NULL DEFAULT (datetime('now', 'localtime')),
    PRIMARY KEY (reader_id, book_id)
);

-- ==================== 三期：四时画卷自定义主题 ====================
CREATE TABLE IF NOT EXISTS custom_themes (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    name              TEXT    NOT NULL,
    slug              TEXT    NOT NULL UNIQUE,
    description       TEXT    NOT NULL DEFAULT '',
    mode              TEXT    NOT NULL DEFAULT 'dark',  -- light / dark
    bg_color          TEXT    NOT NULL DEFAULT '#131210',
    accent_color      TEXT    NOT NULL DEFAULT '#c9a259',
    sub_color         TEXT    NOT NULL DEFAULT '#6ca89b',
    wallpaper_url     TEXT    NOT NULL DEFAULT '',
    wallpaper_opacity REAL    NOT NULL DEFAULT 0.22,
    fx_type           TEXT    NOT NULL DEFAULT 'glow',  -- none / snow / rain / leaf / glow
    playlist_id       INTEGER REFERENCES music_playlists(id) ON DELETE SET NULL,
    sort_order        INTEGER NOT NULL DEFAULT 0,
    created_at        TEXT    NOT NULL DEFAULT (datetime('now', 'localtime'))
);

-- ==================== 四期：阅历墙（书影音游手账） ====================
CREATE TABLE IF NOT EXISTS chronicle_items (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    title         TEXT    NOT NULL,
    category      TEXT    NOT NULL DEFAULT 'game',  -- game / anime / movie / book
    status        TEXT    NOT NULL DEFAULT 'done',  -- want / doing / done
    rating        INTEGER NOT NULL DEFAULT 5,       -- 0-5 朱砂小印
    cover_url     TEXT    NOT NULL DEFAULT '',
    creator       TEXT    NOT NULL DEFAULT '',      -- 导演 / 作者 / 开发商
    review        TEXT    NOT NULL DEFAULT '',      -- 短评
    finished_at   TEXT    NOT NULL DEFAULT '',      -- YYYY-MM-DD
    created_at    TEXT    NOT NULL DEFAULT (datetime('now', 'localtime')),
    updated_at    TEXT    NOT NULL DEFAULT (datetime('now', 'localtime'))
);

-- ==================== 四期：器物架（私人 Homelab 导航） ====================
CREATE TABLE IF NOT EXISTS homelab_services (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    name          TEXT    NOT NULL,
    url           TEXT    NOT NULL,
    group_name    TEXT    NOT NULL DEFAULT '自建服务',
    description   TEXT    NOT NULL DEFAULT '',
    badge         TEXT    NOT NULL DEFAULT '器',
    check_url     TEXT    NOT NULL DEFAULT '',
    sort_order    INTEGER NOT NULL DEFAULT 0,
    created_at    TEXT    NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE INDEX IF NOT EXISTS idx_chronicle_cat_status ON chronicle_items(category, status);
CREATE INDEX IF NOT EXISTS idx_homelab_sort ON homelab_services(group_name, sort_order, id);

CREATE INDEX IF NOT EXISTS idx_articles_category ON articles(category_id);
CREATE INDEX IF NOT EXISTS idx_articles_status_visible ON articles(status, is_visible);
CREATE INDEX IF NOT EXISTS idx_articles_created ON articles(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_music_tracks_playlist ON music_tracks(playlist_id, sort_order, id);
CREATE INDEX IF NOT EXISTS idx_novel_chapters_book ON novel_chapters(book_id, chapter_index);
CREATE INDEX IF NOT EXISTS idx_novel_jobs_status ON novel_jobs(status, id);

-- ==================== 老黄历永久本地缓存 ====================
CREATE TABLE IF NOT EXISTS calendar_daily_cache (
    date_str    TEXT PRIMARY KEY,
    payload     TEXT NOT NULL,
    created_at  TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE TABLE IF NOT EXISTS calendar_hours_cache (
    date_str    TEXT PRIMARY KEY,
    payload     TEXT NOT NULL,
    created_at  TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);
"""


async def open_db() -> aiosqlite.Connection:
    settings = get_settings()
    conn = await aiosqlite.connect(settings.db_file)
    conn.row_factory = aiosqlite.Row
    await conn.execute("PRAGMA journal_mode=WAL;")
    await conn.execute("PRAGMA synchronous=NORMAL;")
    await conn.execute("PRAGMA foreign_keys=ON;")
    await conn.execute("PRAGMA busy_timeout=8000;")
    return conn


async def init_db() -> None:
    conn = await open_db()
    try:
        await conn.executescript(SCHEMA_SQL)
        # 兼容旧库：将单用户 novel_progress(book_id PK) 无损迁移为 (reader_id, book_id) 联合主键
        async with conn.execute("PRAGMA table_info(novel_progress)") as c:
            cols = [r["name"] for r in await c.fetchall()]
        if cols and "reader_id" not in cols:
            await conn.executescript(
                """
                CREATE TABLE novel_progress_v2 (
                    reader_id       TEXT    NOT NULL DEFAULT 'owner',
                    book_id         INTEGER NOT NULL REFERENCES novel_books(id) ON DELETE CASCADE,
                    chapter_index   INTEGER NOT NULL DEFAULT 1,
                    char_offset     INTEGER NOT NULL DEFAULT 0,
                    updated_at      TEXT    NOT NULL DEFAULT (datetime('now', 'localtime')),
                    PRIMARY KEY (reader_id, book_id)
                );
                INSERT INTO novel_progress_v2 (reader_id, book_id, chapter_index, char_offset, updated_at)
                SELECT 'owner', book_id, chapter_index, char_offset, updated_at FROM novel_progress;
                DROP TABLE novel_progress;
                ALTER TABLE novel_progress_v2 RENAME TO novel_progress;
                """
            )
        await conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_novel_progress_reader ON novel_progress(reader_id, updated_at DESC)"
        )
        # 兼容旧库：为 music_tracks 补充 mv_url 字段
        async with conn.execute("PRAGMA table_info(music_tracks)") as c:
            mt_cols = [r["name"] for r in await c.fetchall()]
        if mt_cols and "mv_url" not in mt_cols:
            await conn.execute("ALTER TABLE music_tracks ADD COLUMN mv_url TEXT NOT NULL DEFAULT ''")
        # 确保至少存在一个默认歌单
        async with conn.execute("SELECT COUNT(*) AS cnt FROM music_playlists") as c:
            if (await c.fetchone())["cnt"] == 0:
                await conn.execute(
                    "INSERT INTO music_playlists (name, description, sort_order) VALUES (?, ?, ?)",
                    ("听雨独酌", "默认私藏歌单", 1),
                )
        await conn.commit()
    finally:
        await conn.close()


@asynccontextmanager
async def get_db_ctx() -> AsyncIterator[aiosqlite.Connection]:
    conn = await open_db()
    try:
        yield conn
    finally:
        await conn.close()


async def get_db() -> AsyncIterator[aiosqlite.Connection]:
    conn = await open_db()
    try:
        yield conn
    finally:
        await conn.close()
