from __future__ import annotations

import io
import logging
import re
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

import httpx
import yaml
from PIL import Image

from app.config import get_settings

logger = logging.getLogger(__name__)

FRONTMATTER_RE = re.compile(r"^---\s*\r?\n(.*?)\r?\n---\s*(?:\r?\n|$)", re.DOTALL)
MD_IMAGE_RE = re.compile(r"!\[([^\]]*)\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")


@dataclass
class ParsedMarkdown:
    title: str
    content: str
    summary: str = ""
    cover_url: str = ""
    category_name: str = ""
    tags: list[str] = field(default_factory=list)
    is_top: int = 0
    status: int = 1
    is_visible: int = 1
    created_at: str | None = None


def slugify(text: str) -> str:
    s = re.sub(r"[^\w\u4e00-\u9fff-]+", "-", text.strip().lower())
    s = re.sub(r"-+", "-", s).strip("-")
    return s or f"item-{uuid.uuid4().hex[:6]}"


def generate_summary(markdown_text: str, max_len: int = 180) -> str:
    text = re.sub(r"```[\s\S]*?```", " ", markdown_text)
    text = re.sub(r"!\[[^\]]*\]\([^)]+\)", " ", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    text = re.sub(r"[#>*`~_-]+", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) > max_len:
        return text[:max_len].rstrip() + "…"
    return text


def parse_markdown(raw_text: str, fallback_title: str = "未命名文章") -> ParsedMarkdown:
    text = raw_text.lstrip("\ufeff")
    meta: dict[str, Any] = {}
    body = text

    match = FRONTMATTER_RE.match(text)
    if match:
        yaml_block = match.group(1)
        body = text[match.end() :].lstrip("\r\n")
        try:
            loaded = yaml.safe_load(yaml_block)
            if isinstance(loaded, dict):
                meta = loaded
        except yaml.YAMLError as exc:
            logger.warning("Frontmatter YAML 解析失败，降级为纯文本: %s", exc)

    # 标题优先级：frontmatter.title -> 首个 # H1 -> 文件名
    title = str(meta.get("title") or "").strip()
    if not title:
        h1_match = re.match(r"^\s*#\s+(.+)$", body, re.MULTILINE)
        if h1_match:
            title = h1_match.group(1).strip()
        else:
            title = fallback_title.strip() or "未命名文章"

    summary = str(meta.get("summary") or meta.get("description") or "").strip()
    if not summary:
        summary = generate_summary(body)

    cover_url = str(meta.get("cover") or meta.get("cover_url") or "").strip()
    category_name = str(meta.get("category") or meta.get("categories") or "").strip()
    if isinstance(meta.get("categories"), list) and meta["categories"]:
        category_name = str(meta["categories"][0]).strip()

    raw_tags = meta.get("tags") or meta.get("tag") or []
    tags: list[str] = []
    if isinstance(raw_tags, str):
        tags = [t.strip() for t in re.split(r"[,，]", raw_tags) if t.strip()]
    elif isinstance(raw_tags, list):
        tags = [str(t).strip() for t in raw_tags if str(t).strip()]

    is_top = 1 if str(meta.get("is_top", meta.get("top", "0"))).lower() in {"1", "true", "yes"} else 0
    draft = str(meta.get("draft", "false")).lower() in {"1", "true", "yes"}
    status_val = 0 if draft or str(meta.get("status", "1")) == "0" else 1
    visible_val = 0 if str(meta.get("is_visible", meta.get("visible", "1"))).lower() in {"0", "false", "no"} else 1

    created_at: str | None = None
    raw_date = meta.get("date") or meta.get("created_at")
    if isinstance(raw_date, datetime):
        created_at = raw_date.strftime("%Y-%m-%d %H:%M:%S")
    elif raw_date:
        s = str(raw_date).strip()
        if re.match(r"^\d{4}-\d{2}-\d{2}$", s):
            created_at = f"{s} 00:00:00"
        elif re.match(r"^\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}", s):
            created_at = s.replace("T", " ")[:19]

    return ParsedMarkdown(
        title=title,
        content=body,
        summary=summary,
        cover_url=cover_url,
        category_name=category_name,
        tags=tags,
        is_top=is_top,
        status=status_val,
        is_visible=visible_val,
        created_at=created_at,
    )


def _compress_to_webp(data: bytes, filename: str) -> tuple[bytes, str, str]:
    """将常见图片压缩为 webp，GIF/SVG 保持原样。"""
    lower = filename.lower()
    if lower.endswith(".svg"):
        return data, filename, "image/svg+xml"
    if lower.endswith(".gif"):
        return data, filename, "image/gif"
    try:
        img = Image.open(io.BytesIO(data))
        if img.mode not in ("RGB", "RGBA"):
            img = img.convert("RGBA" if "A" in img.getbands() else "RGB")
        buf = io.BytesIO()
        img.save(buf, format="WEBP", quality=85, method=4)
        stem = Path(filename).stem or uuid.uuid4().hex[:8]
        return buf.getvalue(), f"{stem}.webp", "image/webp"
    except Exception:
        return data, filename, "application/octet-stream"


async def store_image(data: bytes, original_filename: str) -> str:
    """上传图片：若已配置 LskyPro 则优先上传图床，否则保存到本地静态目录。"""
    settings = get_settings()
    compressed, filename, mime = _compress_to_webp(data, original_filename)

    if settings.lsky_url and settings.lsky_token:
        upload_url = f"{settings.lsky_url.rstrip('/')}/api/v1/upload"
        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                resp = await client.post(
                    upload_url,
                    headers={
                        "Authorization": f"Bearer {settings.lsky_token}",
                        "Accept": "application/json",
                    },
                    files={"file": (filename, compressed, mime)},
                )
                payload = resp.json()
                if payload.get("status") and payload.get("data", {}).get("links", {}).get("url"):
                    return str(payload["data"]["links"]["url"])
                logger.warning("LskyPro 上传返回异常，将回退到本地存储: %s", payload)
        except Exception as exc:
            logger.warning("LskyPro 上传失败，回退到本地存储: %s", exc)

    now = datetime.now()
    rel_dir = Path("images") / now.strftime("%Y") / now.strftime("%m")
    target_dir = settings.upload_path / rel_dir
    target_dir.mkdir(parents=True, exist_ok=True)
    ext = Path(filename).suffix or ".webp"
    unique_name = f"{uuid.uuid4().hex[:12]}{ext}"
    (target_dir / unique_name).write_bytes(compressed)
    return f"/uploads/{rel_dir.as_posix()}/{unique_name}"
