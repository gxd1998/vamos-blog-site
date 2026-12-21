from __future__ import annotations

import io
import logging
import re
import uuid
from pathlib import Path
from typing import Any

from mutagen import File as MutagenFile
from PIL import Image

from app.config import get_settings

logger = logging.getLogger(__name__)

AUDIO_EXTS = {".mp3", ".flac", ".m4a", ".wav", ".ogg", ".aac", ".opus"}
MV_EXTS = {".mp4", ".webm", ".mov", ".m4v"}


def _safe_filename(name: str, default_ext: str) -> str:
    stem = Path(name).stem
    ext = Path(name).suffix.lower() or default_ext
    clean = re.sub(r"[^\w\u4e00-\u9fff-]+", "_", stem).strip("_")[:48] or "track"
    return f"{clean}_{uuid.uuid4().hex[:8]}{ext}"


def _extract_embedded_cover(audio_bytes: bytes, ext: str) -> bytes | None:
    try:
        mf = MutagenFile(io.BytesIO(audio_bytes), easy=False)
        if mf is None:
            return None
        # ID3 (MP3)
        tags = getattr(mf, "tags", None)
        if tags:
            for key in list(tags.keys()):
                if str(key).startswith("APIC"):
                    return bytes(tags[key].data)
            if "covr" in tags and tags["covr"]:
                return bytes(tags["covr"][0])
        # FLAC pictures
        pics = getattr(mf, "pictures", None)
        if pics:
            return bytes(pics[0].data)
    except Exception as exc:
        logger.debug("提取内嵌封面忽略 (%s): %s", ext, exc)
    return None


def parse_audio_metadata(audio_bytes: bytes, filename: str) -> dict[str, Any]:
    """用 mutagen 提取歌名、歌手、专辑、时长与内嵌封面。"""
    stem = Path(filename).stem
    ext = Path(filename).suffix.lower()
    # 若文件名形如 "歌手 - 歌名" 自动拆分兜底
    fallback_artist = "未知歌手"
    fallback_title = stem
    if " - " in stem:
        parts = stem.split(" - ", 1)
        if parts[0].strip() and parts[1].strip():
            fallback_artist = parts[0].strip()
            fallback_title = parts[1].strip()

    title = fallback_title
    artist = fallback_artist
    album = ""
    duration = 0

    try:
        mf = MutagenFile(io.BytesIO(audio_bytes), easy=True)
        if mf is not None:
            if getattr(mf, "info", None) and getattr(mf.info, "length", None):
                duration = int(round(mf.info.length))
            if mf.tags:
                t = mf.tags.get("title")
                a = mf.tags.get("artist")
                al = mf.tags.get("album")
                if t and str(t[0]).strip():
                    title = str(t[0]).strip()
                if a and str(a[0]).strip():
                    artist = str(a[0]).strip()
                if al and str(al[0]).strip():
                    album = str(al[0]).strip()
    except Exception as exc:
        logger.warning("解析音频标签失败 (%s): %s", filename, exc)

    cover_bytes = _extract_embedded_cover(audio_bytes, ext)
    return {
        "title": title,
        "artist": artist,
        "album": album,
        "duration": duration,
        "cover_bytes": cover_bytes,
    }


def save_cover_bytes(raw_bytes: bytes, hint_name: str = "cover") -> str:
    settings = get_settings()
    cover_dir = settings.music_path / "cover"
    cover_dir.mkdir(parents=True, exist_ok=True)
    stem = re.sub(r"[^\w\u4e00-\u9fff-]+", "_", Path(hint_name).stem).strip("_")[:32] or "cover"
    fname = f"{stem}_{uuid.uuid4().hex[:8]}.webp"
    try:
        img = Image.open(io.BytesIO(raw_bytes))
        if img.mode not in ("RGB", "RGBA"):
            img = img.convert("RGB")
        img.thumbnail((600, 600))
        img.save(cover_dir / fname, format="WEBP", quality=84)
    except Exception:
        fname = f"{stem}_{uuid.uuid4().hex[:8]}.jpg"
        (cover_dir / fname).write_bytes(raw_bytes)
    return f"/media/music/cover/{fname}"


def save_audio_file(raw_bytes: bytes, filename: str) -> str:
    settings = get_settings()
    audio_dir = settings.music_path / "audio"
    audio_dir.mkdir(parents=True, exist_ok=True)
    saved_name = _safe_filename(filename, ".mp3")
    (audio_dir / saved_name).write_bytes(raw_bytes)
    return f"/media/music/audio/{saved_name}"


def save_lrc_file(raw_bytes: bytes, filename: str) -> str:
    settings = get_settings()
    lrc_dir = settings.music_path / "lyric"
    lrc_dir.mkdir(parents=True, exist_ok=True)
    # 统一转 UTF-8 存储，避免 GBK 歌词前端乱码
    try:
        text = raw_bytes.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw_bytes.decode("gb18030", errors="replace")
    saved_name = _safe_filename(filename, ".lrc")
    if not saved_name.endswith(".lrc"):
        saved_name = f"{Path(saved_name).stem}.lrc"
    (lrc_dir / saved_name).write_text(text, encoding="utf-8")
    return f"/media/music/lyric/{saved_name}"


def save_mv_file(raw_bytes: bytes, filename: str) -> str:
    settings = get_settings()
    mv_dir = settings.music_path / "mv"
    mv_dir.mkdir(parents=True, exist_ok=True)
    saved_name = _safe_filename(filename, ".mp4")
    (mv_dir / saved_name).write_bytes(raw_bytes)
    return f"/media/music/mv/{saved_name}"


def remove_media_url(url: str) -> None:
    if not url or not url.startswith("/media/music/"):
        return
    rel = url.removeprefix("/media/music/")
    target = (get_settings().music_path / rel).resolve()
    root = get_settings().music_path.resolve()
    try:
        target.relative_to(root)
        if target.is_file():
            target.unlink()
    except Exception:
        pass
