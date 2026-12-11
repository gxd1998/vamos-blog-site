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
from app.services.markdown_import import slugify

router = APIRouter(tags=["themes"])


def _save_wallpaper(raw: bytes, filename: str) -> str:
    settings = get_settings()
    target_dir = settings.upload_path / "themes"
    target_dir.mkdir(parents=True, exist_ok=True)
    stem = f"scroll_{uuid.uuid4().hex[:10]}"
    try:
        img = Image.open(io.BytesIO(raw))
        if img.mode not in ("RGB", "RGBA"):
            img = img.convert("RGB")
        img.thumbnail((2200, 1600))
        out = target_dir / f"{stem}.webp"
        img.save(out, format="WEBP", quality=84, method=4)
        return f"/uploads/themes/{out.name}"
    except Exception:
        ext = Path(filename).suffix.lower() or ".jpg"
        out = target_dir / f"{stem}{ext}"
        out.write_bytes(raw)
        return f"/uploads/themes/{out.name}"


def _delete_wallpaper(url: str) -> None:
    if not url or not url.startswith("/uploads/themes/"):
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


@router.get("/api/themes")
async def list_custom_themes(db: aiosqlite.Connection = Depends(get_db)) -> list[dict[str, Any]]:
    sql = """
        SELECT t.*, p.name AS playlist_name
        FROM custom_themes t
        LEFT JOIN music_playlists p ON p.id = t.playlist_id
        ORDER BY t.sort_order ASC, t.id DESC
    """
    async with db.execute(sql) as c:
        return [dict(r) for r in await c.fetchall()]


@router.post("/api/admin/themes", dependencies=[Depends(require_admin)])
async def create_custom_theme(
    name: str = Form(...),
    description: str = Form(""),
    mode: str = Form("dark"),
    bg_color: str = Form("#131210"),
    accent_color: str = Form("#c9a259"),
    sub_color: str = Form("#6ca89b"),
    wallpaper_opacity: float = Form(0.22),
    fx_type: str = Form("glow"),
    playlist_id: int | None = Form(None),
    wallpaper: UploadFile | None = File(None),
    db: aiosqlite.Connection = Depends(get_db),
) -> dict[str, Any]:
    clean_name = name.strip()
    if not clean_name:
        raise HTTPException(status_code=400, detail="画卷名称不能为空")

    slug = f"{slugify(clean_name)}-{uuid.uuid4().hex[:5]}"
    wallpaper_url = ""
    if wallpaper and wallpaper.filename:
        data = await wallpaper.read()
        if data:
            if len(data) > 20 * 1024 * 1024:
                raise HTTPException(status_code=400, detail="壁纸文件不能超过 20MB")
            wallpaper_url = _save_wallpaper(data, wallpaper.filename)

    safe_mode = "light" if mode == "light" else "dark"
    safe_fx = fx_type if fx_type in {"none", "snow", "rain", "leaf", "glow"} else "none"
    safe_opacity = max(0.0, min(0.85, float(wallpaper_opacity)))
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    cur = await db.execute(
        """
        INSERT INTO custom_themes
            (name, slug, description, mode, bg_color, accent_color, sub_color,
             wallpaper_url, wallpaper_opacity, fx_type, playlist_id, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        [
            clean_name,
            slug,
            description.strip(),
            safe_mode,
            bg_color.strip() or ("#f6f2e9" if safe_mode == "light" else "#131210"),
            accent_color.strip() or "#b53526",
            sub_color.strip() or "#3a6860",
            wallpaper_url,
            safe_opacity,
            safe_fx,
            playlist_id,
            now,
        ],
    )
    await db.commit()
    new_id = int(cur.lastrowid)
    async with db.execute(
        """
        SELECT t.*, p.name AS playlist_name
        FROM custom_themes t
        LEFT JOIN music_playlists p ON p.id = t.playlist_id
        WHERE t.id = ?
        """,
        [new_id],
    ) as c:
        return dict(await c.fetchone())


@router.put("/api/admin/themes/{theme_id}", dependencies=[Depends(require_admin)])
async def update_custom_theme(
    theme_id: int,
    name: str = Form(...),
    description: str = Form(""),
    mode: str = Form("dark"),
    bg_color: str = Form("#131210"),
    accent_color: str = Form("#c9a259"),
    sub_color: str = Form("#6ca89b"),
    wallpaper_opacity: float = Form(0.22),
    fx_type: str = Form("glow"),
    playlist_id: int | None = Form(None),
    clear_wallpaper: bool = Form(False),
    wallpaper: UploadFile | None = File(None),
    db: aiosqlite.Connection = Depends(get_db),
) -> dict[str, Any]:
    async with db.execute("SELECT * FROM custom_themes WHERE id = ?", [theme_id]) as c:
        row = await c.fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="画卷不存在")

    wallpaper_url = row["wallpaper_url"]
    if clear_wallpaper:
        _delete_wallpaper(wallpaper_url)
        wallpaper_url = ""
    if wallpaper and wallpaper.filename:
        data = await wallpaper.read()
        if data:
            _delete_wallpaper(wallpaper_url)
            wallpaper_url = _save_wallpaper(data, wallpaper.filename)

    safe_mode = "light" if mode == "light" else "dark"
    safe_fx = fx_type if fx_type in {"none", "snow", "rain", "leaf", "glow"} else "none"
    safe_opacity = max(0.0, min(0.85, float(wallpaper_opacity)))

    await db.execute(
        """
        UPDATE custom_themes
        SET name = ?, description = ?, mode = ?, bg_color = ?, accent_color = ?,
            sub_color = ?, wallpaper_url = ?, wallpaper_opacity = ?, fx_type = ?, playlist_id = ?
        WHERE id = ?
        """,
        [
            name.strip() or row["name"],
            description.strip(),
            safe_mode,
            bg_color.strip() or row["bg_color"],
            accent_color.strip() or row["accent_color"],
            sub_color.strip() or row["sub_color"],
            wallpaper_url,
            safe_opacity,
            safe_fx,
            playlist_id,
            theme_id,
        ],
    )
    await db.commit()
    async with db.execute(
        """
        SELECT t.*, p.name AS playlist_name
        FROM custom_themes t
        LEFT JOIN music_playlists p ON p.id = t.playlist_id
        WHERE t.id = ?
        """,
        [theme_id],
    ) as c:
        return dict(await c.fetchone())


@router.delete("/api/admin/themes/{theme_id}", dependencies=[Depends(require_admin)])
async def delete_custom_theme(
    theme_id: int, db: aiosqlite.Connection = Depends(get_db)
) -> dict[str, Any]:
    async with db.execute("SELECT wallpaper_url FROM custom_themes WHERE id = ?", [theme_id]) as c:
        row = await c.fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="画卷不存在")
    _delete_wallpaper(row["wallpaper_url"])
    await db.execute("DELETE FROM custom_themes WHERE id = ?", [theme_id])
    await db.commit()
    return {"deleted": True, "id": theme_id}
