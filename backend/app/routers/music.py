from __future__ import annotations

from pathlib import Path
from typing import Any

import aiosqlite
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from pydantic import BaseModel, Field

from app.db import get_db
from app.deps import require_admin
from app.services.music_service import (
    AUDIO_EXTS,
    MV_EXTS,
    parse_audio_metadata,
    remove_media_url,
    save_audio_file,
    save_cover_bytes,
    save_lrc_file,
    save_mv_file,
)

router = APIRouter(tags=["music"])


class PlaylistPayload(BaseModel):
    name: str = Field(..., min_length=1, max_length=64)
    description: str = ""
    sort_order: int = 0


class TrackUpdatePayload(BaseModel):
    title: str | None = None
    artist: str | None = None
    album: str | None = None
    mv_url: str | None = None
    playlist_id: int | None = None
    sort_order: int | None = None


@router.get("/api/music/playlists")
async def list_playlists(db: aiosqlite.Connection = Depends(get_db)) -> list[dict[str, Any]]:
    sql = """
        SELECT p.id, p.name, p.description, p.cover_url, p.sort_order, p.created_at,
               COUNT(t.id) AS track_count
        FROM music_playlists p
        LEFT JOIN music_tracks t ON t.playlist_id = p.id
        GROUP BY p.id
        ORDER BY p.sort_order ASC, p.id ASC
    """
    async with db.execute(sql) as c:
        return [dict(r) for r in await c.fetchall()]


@router.get("/api/music/playlists/{playlist_id}")
async def get_playlist_detail(
    playlist_id: int, db: aiosqlite.Connection = Depends(get_db)
) -> dict[str, Any]:
    async with db.execute("SELECT * FROM music_playlists WHERE id = ?", [playlist_id]) as c:
        pl = await c.fetchone()
    if pl is None:
        raise HTTPException(status_code=404, detail="歌单不存在")
    async with db.execute(
        "SELECT * FROM music_tracks WHERE playlist_id = ? ORDER BY sort_order ASC, id DESC",
        [playlist_id],
    ) as c:
        tracks = [dict(r) for r in await c.fetchall()]
    return {**dict(pl), "tracks": tracks}


@router.get("/api/music/tracks")
async def list_tracks(
    playlist_id: int | None = None,
    db: aiosqlite.Connection = Depends(get_db),
) -> list[dict[str, Any]]:
    if playlist_id is not None:
        sql = "SELECT * FROM music_tracks WHERE playlist_id = ? ORDER BY sort_order ASC, id DESC"
        params: list[Any] = [playlist_id]
    else:
        sql = "SELECT * FROM music_tracks ORDER BY sort_order ASC, id DESC"
        params = []
    async with db.execute(sql, params) as c:
        return [dict(r) for r in await c.fetchall()]


# ==================== 管理端接口 ====================

@router.post("/api/admin/music/playlists", dependencies=[Depends(require_admin)])
async def create_playlist(
    payload: PlaylistPayload, db: aiosqlite.Connection = Depends(get_db)
) -> dict[str, Any]:
    cur = await db.execute(
        "INSERT INTO music_playlists (name, description, sort_order) VALUES (?, ?, ?)",
        [payload.name.strip(), payload.description.strip(), payload.sort_order],
    )
    await db.commit()
    return {"id": int(cur.lastrowid), "name": payload.name.strip(), "description": payload.description.strip()}


@router.put("/api/admin/music/playlists/{playlist_id}", dependencies=[Depends(require_admin)])
async def update_playlist(
    playlist_id: int,
    payload: PlaylistPayload,
    db: aiosqlite.Connection = Depends(get_db),
) -> dict[str, Any]:
    await db.execute(
        "UPDATE music_playlists SET name = ?, description = ?, sort_order = ? WHERE id = ?",
        [payload.name.strip(), payload.description.strip(), payload.sort_order, playlist_id],
    )
    await db.commit()
    return {"id": playlist_id, "name": payload.name.strip()}


@router.delete("/api/admin/music/playlists/{playlist_id}", dependencies=[Depends(require_admin)])
async def delete_playlist(playlist_id: int, db: aiosqlite.Connection = Depends(get_db)) -> dict[str, Any]:
    async with db.execute(
        "SELECT audio_url, lrc_url, cover_url, mv_url FROM music_tracks WHERE playlist_id = ?",
        [playlist_id],
    ) as c:
        rows = await c.fetchall()
    for r in rows:
        remove_media_url(r["audio_url"])
        remove_media_url(r["lrc_url"])
        remove_media_url(r["cover_url"])
        remove_media_url(r["mv_url"])
    await db.execute("DELETE FROM music_playlists WHERE id = ?", [playlist_id])
    await db.commit()
    return {"deleted": True, "id": playlist_id}


@router.post("/api/admin/music/upload", dependencies=[Depends(require_admin)])
async def batch_upload_tracks(
    files: list[UploadFile] = File(...),
    playlist_id: int | None = Form(None),
    db: aiosqlite.Connection = Depends(get_db),
) -> dict[str, Any]:
    """支持一次拖入多个音频文件与同名 .lrc 歌词文件，自动提取标签与内嵌封面。"""
    target_pl = playlist_id
    if target_pl is None:
        async with db.execute("SELECT id FROM music_playlists ORDER BY sort_order ASC, id ASC LIMIT 1") as c:
            row = await c.fetchone()
            if row:
                target_pl = int(row["id"])
            else:
                cur = await db.execute(
                    "INSERT INTO music_playlists (name, description, sort_order) VALUES (?, ?, ?)",
                    ("听雨独酌", "默认私藏歌单", 1),
                )
                target_pl = int(cur.lastrowid)

    audio_uploads: list[tuple[str, bytes]] = []
    lrc_by_stem: dict[str, tuple[str, bytes]] = {}
    cover_by_stem: dict[str, tuple[str, bytes]] = {}
    mv_by_stem: dict[str, tuple[str, bytes]] = {}

    for uf in files:
        fname = uf.filename or ""
        ext = Path(fname).suffix.lower()
        stem = Path(fname).stem.strip().lower()
        data = await uf.read()
        if not data:
            continue
        if ext in AUDIO_EXTS:
            audio_uploads.append((fname, data))
        elif ext == ".lrc":
            lrc_by_stem[stem] = (fname, data)
        elif ext in {".jpg", ".jpeg", ".png", ".webp"}:
            cover_by_stem[stem] = (fname, data)
        elif ext in MV_EXTS:
            mv_by_stem[stem] = (fname, data)

    results: list[dict[str, Any]] = []
    for fname, data in audio_uploads:
        stem_key = Path(fname).stem.strip().lower()
        meta = parse_audio_metadata(data, fname)
        audio_url = save_audio_file(data, fname)

        lrc_url = ""
        if stem_key in lrc_by_stem:
            lrc_fname, lrc_bytes = lrc_by_stem[stem_key]
            lrc_url = save_lrc_file(lrc_bytes, lrc_fname)

        mv_url = ""
        if stem_key in mv_by_stem:
            mv_fname, mv_bytes = mv_by_stem[stem_key]
            mv_url = save_mv_file(mv_bytes, mv_fname)

        cover_url = ""
        if stem_key in cover_by_stem:
            c_fname, c_bytes = cover_by_stem[stem_key]
            cover_url = save_cover_bytes(c_bytes, c_fname)
        elif meta["cover_bytes"]:
            cover_url = save_cover_bytes(meta["cover_bytes"], fname)

        cur = await db.execute(
            """
            INSERT INTO music_tracks (playlist_id, title, artist, album, cover_url, audio_url, lrc_url, mv_url, duration)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                target_pl,
                meta["title"],
                meta["artist"],
                meta["album"],
                cover_url,
                audio_url,
                lrc_url,
                mv_url,
                meta["duration"],
            ],
        )
        results.append(
            {
                "ok": True,
                "id": int(cur.lastrowid),
                "title": meta["title"],
                "artist": meta["artist"],
                "duration": meta["duration"],
                "has_lrc": bool(lrc_url),
                "has_mv": bool(mv_url),
                "has_cover": bool(cover_url),
            }
        )

    # 若只传了 .lrc，尝试按歌名匹配已有曲目补全歌词
    if not audio_uploads and lrc_by_stem:
        for stem_key, (lrc_fname, lrc_bytes) in lrc_by_stem.items():
            title_stem = Path(lrc_fname).stem.strip()
            async with db.execute(
                "SELECT id, lrc_url FROM music_tracks WHERE lower(title) = ? LIMIT 1",
                [title_stem.lower()],
            ) as c:
                row = await c.fetchone()
            if row:
                remove_media_url(row["lrc_url"])
                new_lrc = save_lrc_file(lrc_bytes, lrc_fname)
                await db.execute("UPDATE music_tracks SET lrc_url = ? WHERE id = ?", [new_lrc, row["id"]])
                results.append({"ok": True, "id": row["id"], "title": title_stem, "action": "lrc_attached"})
            else:
                results.append({"ok": False, "title": title_stem, "error": "未找到同名歌曲"})

    # 若只传了 MV 视频，尝试按歌名匹配已有曲目关联 MV
    if not audio_uploads and mv_by_stem:
        for stem_key, (mv_fname, mv_bytes) in mv_by_stem.items():
            title_stem = Path(mv_fname).stem.strip()
            clean_title = title_stem.split(" - ", 1)[1].strip() if " - " in title_stem else title_stem
            async with db.execute(
                "SELECT id, mv_url FROM music_tracks WHERE lower(title) IN (?, ?) LIMIT 1",
                [title_stem.lower(), clean_title.lower()],
            ) as c:
                row = await c.fetchone()
            if row:
                remove_media_url(row["mv_url"])
                new_mv = save_mv_file(mv_bytes, mv_fname)
                await db.execute("UPDATE music_tracks SET mv_url = ? WHERE id = ?", [new_mv, row["id"]])
                results.append({"ok": True, "id": row["id"], "title": clean_title, "action": "mv_attached"})
            else:
                results.append({"ok": False, "title": title_stem, "error": "未找到同名歌曲"})

    await db.commit()
    return {"results": results}


@router.put("/api/admin/music/tracks/{track_id}", dependencies=[Depends(require_admin)])
async def update_track(
    track_id: int,
    payload: TrackUpdatePayload,
    db: aiosqlite.Connection = Depends(get_db),
) -> dict[str, Any]:
    async with db.execute("SELECT * FROM music_tracks WHERE id = ?", [track_id]) as c:
        row = await c.fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="曲目不存在")
    next_mv = payload.mv_url.strip() if payload.mv_url is not None else row["mv_url"]
    if payload.mv_url is not None and row["mv_url"] and row["mv_url"] != next_mv:
        remove_media_url(row["mv_url"])
    await db.execute(
        """
        UPDATE music_tracks
        SET title = ?, artist = ?, album = ?, mv_url = ?, playlist_id = ?, sort_order = ?
        WHERE id = ?
        """,
        [
            payload.title.strip() if payload.title is not None else row["title"],
            payload.artist.strip() if payload.artist is not None else row["artist"],
            payload.album.strip() if payload.album is not None else row["album"],
            next_mv,
            payload.playlist_id if payload.playlist_id is not None else row["playlist_id"],
            payload.sort_order if payload.sort_order is not None else row["sort_order"],
            track_id,
        ],
    )
    await db.commit()
    return {"updated": True, "id": track_id, "mv_url": next_mv}


@router.post("/api/admin/music/tracks/{track_id}/lrc", dependencies=[Depends(require_admin)])
async def upload_track_lrc(
    track_id: int,
    file: UploadFile = File(...),
    db: aiosqlite.Connection = Depends(get_db),
) -> dict[str, Any]:
    async with db.execute("SELECT lrc_url FROM music_tracks WHERE id = ?", [track_id]) as c:
        row = await c.fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="曲目不存在")
    raw = await file.read()
    remove_media_url(row["lrc_url"])
    lrc_url = save_lrc_file(raw, file.filename or f"{track_id}.lrc")
    await db.execute("UPDATE music_tracks SET lrc_url = ? WHERE id = ?", [lrc_url, track_id])
    await db.commit()
    return {"lrc_url": lrc_url}


@router.post("/api/admin/music/tracks/{track_id}/mv", dependencies=[Depends(require_admin)])
async def upload_track_mv(
    track_id: int,
    file: UploadFile = File(...),
    db: aiosqlite.Connection = Depends(get_db),
) -> dict[str, Any]:
    async with db.execute("SELECT mv_url FROM music_tracks WHERE id = ?", [track_id]) as c:
        row = await c.fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="曲目不存在")
    fname = file.filename or f"{track_id}.mp4"
    ext = Path(fname).suffix.lower()
    if ext not in MV_EXTS:
        raise HTTPException(status_code=400, detail="仅支持 mp4 / webm / mov / m4v 格式视频")
    raw = await file.read()
    if not raw:
        raise HTTPException(status_code=400, detail="上传文件为空")
    remove_media_url(row["mv_url"])
    mv_url = save_mv_file(raw, fname)
    await db.execute("UPDATE music_tracks SET mv_url = ? WHERE id = ?", [mv_url, track_id])
    await db.commit()
    return {"mv_url": mv_url}


@router.delete("/api/admin/music/tracks/{track_id}/mv", dependencies=[Depends(require_admin)])
async def delete_track_mv(
    track_id: int,
    db: aiosqlite.Connection = Depends(get_db),
) -> dict[str, Any]:
    async with db.execute("SELECT mv_url FROM music_tracks WHERE id = ?", [track_id]) as c:
        row = await c.fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="曲目不存在")
    remove_media_url(row["mv_url"])
    await db.execute("UPDATE music_tracks SET mv_url = '' WHERE id = ?", [track_id])
    await db.commit()
    return {"deleted": True, "id": track_id}


@router.delete("/api/admin/music/tracks/{track_id}", dependencies=[Depends(require_admin)])
async def delete_track(track_id: int, db: aiosqlite.Connection = Depends(get_db)) -> dict[str, Any]:
    async with db.execute(
        "SELECT audio_url, lrc_url, cover_url, mv_url FROM music_tracks WHERE id = ?", [track_id]
    ) as c:
        row = await c.fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="曲目不存在")
    remove_media_url(row["audio_url"])
    remove_media_url(row["lrc_url"])
    remove_media_url(row["cover_url"])
    remove_media_url(row["mv_url"])
    await db.execute("DELETE FROM music_tracks WHERE id = ?", [track_id])
    await db.commit()
    return {"deleted": True, "id": track_id}
