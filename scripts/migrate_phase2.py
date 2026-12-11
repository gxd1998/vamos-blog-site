#!/usr/bin/env python3
"""将导出的 22 本小说（含章节与阅读进度）及 3 首测试歌曲无损导入 SQLite。"""
from __future__ import annotations

import json
import shutil
import sqlite3
import sys
from pathlib import Path


def load_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    out: list[dict] = []
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                out.append(json.loads(line))
    return out


def map_novel_cover(raw_url: str | None) -> str:
    if not raw_url:
        return ""
    u = raw_url.strip()
    if "/novel-covers/" in u:
        fname = u.split("/novel-covers/", 1)[1]
        return f"/media/novel-covers/{fname}"
    return u


def resolve_old_upload(url: str | None, old_upload_root: Path) -> Path | None:
    if not url:
        return None
    u = url.strip()
    for prefix in ("/profile/", "/prod-api/profile/", "/dev-api/profile/"):
        if prefix in u:
            rel = u.split(prefix, 1)[1].lstrip("/")
            p = old_upload_root / rel
            if p.is_file():
                return p
    if u.startswith("/theme/"):
        p = old_upload_root / u.lstrip("/")
        if p.is_file():
            return p
    return None


def main() -> None:
    if len(sys.argv) != 5:
        print("Usage: migrate_phase2.py <export_dir> <sqlite_db> <old_upload_root> <new_music_dir>")
        sys.exit(1)

    export_dir = Path(sys.argv[1])
    db_path = Path(sys.argv[2])
    old_upload = Path(sys.argv[3])
    new_music = Path(sys.argv[4])

    for sub in ("audio", "lyric", "cover"):
        (new_music / sub).mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA foreign_keys=ON;")

    # 确保二期表已存在
    conn.executescript(
        """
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
            duration    INTEGER NOT NULL DEFAULT 0,
            sort_order  INTEGER NOT NULL DEFAULT 0,
            created_at  TEXT    NOT NULL DEFAULT (datetime('now', 'localtime'))
        );
        CREATE TABLE IF NOT EXISTS novel_books (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            book_id         TEXT    NOT NULL UNIQUE,
            title           TEXT    NOT NULL DEFAULT '',
            author          TEXT    NOT NULL DEFAULT '',
            description     TEXT    NOT NULL DEFAULT '',
            cover_url       TEXT    NOT NULL DEFAULT '',
            category        TEXT    NOT NULL DEFAULT '',
            status          INTEGER NOT NULL DEFAULT 0,
            word_count      INTEGER NOT NULL DEFAULT 0,
            score           REAL    DEFAULT NULL,
            chapters_count  INTEGER NOT NULL DEFAULT 0,
            download_status TEXT    NOT NULL DEFAULT 'none',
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
            status              TEXT    NOT NULL DEFAULT 'queued',
            progress_percent    INTEGER NOT NULL DEFAULT 0,
            message             TEXT    NOT NULL DEFAULT '',
            created_at          TEXT    NOT NULL DEFAULT (datetime('now', 'localtime')),
            updated_at          TEXT    NOT NULL DEFAULT (datetime('now', 'localtime'))
        );
        CREATE TABLE IF NOT EXISTS novel_progress (
            book_id         INTEGER PRIMARY KEY REFERENCES novel_books(id) ON DELETE CASCADE,
            chapter_index   INTEGER NOT NULL DEFAULT 1,
            char_offset     INTEGER NOT NULL DEFAULT 0,
            updated_at      TEXT    NOT NULL DEFAULT (datetime('now', 'localtime'))
        );
        CREATE INDEX IF NOT EXISTS idx_music_tracks_playlist ON music_tracks(playlist_id, sort_order, id);
        CREATE INDEX IF NOT EXISTS idx_novel_chapters_book ON novel_chapters(book_id, chapter_index);
        CREATE INDEX IF NOT EXISTS idx_novel_jobs_status ON novel_jobs(status, id);
        """
    )

    # 1. 导入全部小说书籍
    books = load_jsonl(export_dir / "novel_books.jsonl")
    valid_book_ids: set[int] = set()
    for b in books:
        bid = int(b["id"])
        valid_book_ids.add(bid)
        conn.execute(
            """
            INSERT OR REPLACE INTO novel_books
            (id, book_id, title, author, description, cover_url, category, status,
             word_count, score, chapters_count, download_status, file_path, file_format,
             created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
                    COALESCE(?, datetime('now', 'localtime')),
                    COALESCE(?, datetime('now', 'localtime')))
            """,
            (
                bid,
                b["book_id"],
                b.get("title") or "",
                b.get("author") or "",
                b.get("description") or "",
                map_novel_cover(b.get("cover_url")),
                b.get("category") or "",
                int(b.get("status") or 0),
                int(b.get("word_count") or 0),
                float(b["score"]) if b.get("score") is not None else None,
                int(b.get("chapters_count") or 0),
                b.get("download_status") or "done",
                b.get("file_path") or "",
                b.get("file_format") or "txt",
                b.get("created_at"),
                b.get("updated_at"),
            ),
        )

    # 2. 导入全部章节（流式批量插入，内存友好）
    chapters_file = export_dir / "novel_chapters.jsonl"
    ch_count = 0
    batch: list[tuple] = []
    if chapters_file.exists():
        with chapters_file.open("r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                ch = json.loads(line)
                bid = int(ch["book_id"])
                if bid not in valid_book_ids:
                    continue
                batch.append(
                    (
                        bid,
                        int(ch["chapter_index"]),
                        ch.get("title") or "",
                        int(ch.get("word_count") or 0),
                        ch.get("content") or "",
                    )
                )
                if len(batch) >= 500:
                    conn.executemany(
                        """
                        INSERT OR REPLACE INTO novel_chapters (book_id, chapter_index, title, word_count, content)
                        VALUES (?, ?, ?, ?, ?)
                        """,
                        batch,
                    )
                    ch_count += len(batch)
                    batch.clear()
        if batch:
            conn.executemany(
                """
                INSERT OR REPLACE INTO novel_chapters (book_id, chapter_index, title, word_count, content)
                VALUES (?, ?, ?, ?, ?)
                """,
                batch,
            )
            ch_count += len(batch)

    # 3. 导入阅读进度（每本书取最新一条）
    progress_rows = load_jsonl(export_dir / "novel_progress.jsonl")
    prog_by_book: dict[int, dict] = {}
    for p in progress_rows:
        bid = int(p["book_id"])
        if bid not in valid_book_ids:
            continue
        prev = prog_by_book.get(bid)
        if not prev or (p.get("updated_at") or "") >= (prev.get("updated_at") or ""):
            prog_by_book[bid] = p
    for bid, p in prog_by_book.items():
        conn.execute(
            """
            INSERT OR REPLACE INTO novel_progress (book_id, chapter_index, char_offset, updated_at)
            VALUES (?, ?, ?, COALESCE(?, datetime('now', 'localtime')))
            """,
            (bid, int(p.get("chapter_index") or 1), int(p.get("char_offset") or 0), p.get("updated_at")),
        )

    # 4. 精选保留 3 首带歌词且音频存在的测试曲
    cur = conn.execute("SELECT id FROM music_playlists ORDER BY sort_order ASC, id ASC LIMIT 1")
    pl_row = cur.fetchone()
    if pl_row:
        pl_id = int(pl_row[0])
    else:
        c2 = conn.execute(
            "INSERT INTO music_playlists (name, description, sort_order) VALUES (?, ?, ?)",
            ("听雨独酌", "默认私藏歌单（已保留 3 首测试曲，可随时上传新歌）", 1),
        )
        pl_id = int(c2.lastrowid)

    conn.execute("DELETE FROM music_tracks")
    sample_candidates = load_jsonl(export_dir / "music_samples.jsonl")
    kept_tracks: list[str] = []
    for s in sample_candidates:
        if len(kept_tracks) >= 3:
            break
        src_audio = resolve_old_upload(s.get("audio_url"), old_upload)
        if not src_audio:
            continue
        dst_audio = new_music / "audio" / src_audio.name
        shutil.copy2(src_audio, dst_audio)

        lrc_url = ""
        src_lrc = resolve_old_upload(s.get("lrc_url"), old_upload)
        if src_lrc:
            dst_lrc = new_music / "lyric" / src_lrc.name
            try:
                text = src_lrc.read_bytes().decode("utf-8-sig")
            except UnicodeDecodeError:
                text = src_lrc.read_bytes().decode("gb18030", errors="replace")
            dst_lrc.write_text(text, encoding="utf-8")
            lrc_url = f"/media/music/lyric/{dst_lrc.name}"

        cover_url = s.get("cover_url") or ""
        src_cover = resolve_old_upload(cover_url, old_upload)
        if src_cover:
            dst_cover = new_music / "cover" / src_cover.name
            shutil.copy2(src_cover, dst_cover)
            cover_url = f"/media/music/cover/{dst_cover.name}"

        conn.execute(
            """
            INSERT INTO music_tracks (playlist_id, title, artist, album, cover_url, audio_url, lrc_url, duration, sort_order)
            VALUES (?, ?, ?, '', ?, ?, ?, ?, ?)
            """,
            (
                pl_id,
                s.get("name") or src_audio.stem,
                s.get("artist") or "未知歌手",
                cover_url,
                f"/media/music/audio/{dst_audio.name}",
                lrc_url,
                int(s.get("duration") or 0),
                len(kept_tracks) + 1,
            ),
        )
        kept_tracks.append(f"{s.get('name')} - {s.get('artist')} ({'含LRC' if lrc_url else '无LRC'})")

    conn.commit()
    conn.close()
    print(
        f"Phase 2 migration OK: {len(books)} books, {ch_count} chapters, "
        f"{len(prog_by_book)} reading progresses, {len(kept_tracks)} sample tracks: {kept_tracks}"
    )


if __name__ == "__main__":
    main()
