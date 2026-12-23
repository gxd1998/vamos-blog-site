from __future__ import annotations

import html
import io
import re
import xml.etree.ElementTree as ET
import zipfile
from dataclasses import dataclass

# tomato-novel-downloader 导出的标准分隔格式（头部 ====，每章结尾 ----）
TOMATO_HEADER_SEP_RE = re.compile(r"\n={20,}\n+")
TOMATO_CHAPTER_SEP_RE = re.compile(r"\n-{20,}(?:\n+|$)")
VOLUME_BANNER_RE = re.compile(r"^【[^】]{1,40}】$")

# 标准中文章节标题（第X章/回/节/卷，含可选番外/序章/楔子/尾声）
# 要求单位字后必须为行尾或标题分隔符，避免误切正文中的「第一回合，…」「第一节课…」「第三章上写的是…」等句子
STANDARD_CHAPTER_RE = re.compile(
    r"^[ \t\u3000\ufeff]*(?:"
    r"第[ \t\u3000]*[0-9零一二三四五六七八九十百千万两〇]+[ \t\u3000]*[章回节卷]"
    r"(?:[ \t\u3000：:、·\-—（(\[【][^\n]{0,45})?"
    r"|(?:序章|楔子|引子|尾声|终章|番外(?:[ \t\u3000：:0-9零一二三四五六七八九十]+)?)"
    r"(?:[ \t\u3000：:、·\-—（(\[【][^\n]{0,45})?"
    r")[ \t\u3000]*$",
    re.MULTILINE,
)

# 兜底数字编号标题（仅当全书无标准「第X章」标题时启用，排除句末标点与超长正文行）
NUMERIC_CHAPTER_RE = re.compile(
    r"^[\u3000 \t\ufeff]*([0-9]{1,5}[.．、][ \t\u3000]*[^\n。！？!?]{1,40})$",
    re.MULTILINE,
)

TAG_RE = re.compile(r"<[^>]+>")
BLOCK_BREAK_RE = re.compile(r"</?(?:p|div|br|h[1-6]|li)[^>]*>", re.IGNORECASE)


@dataclass
class ParsedChapter:
    chapter_index: int
    title: str
    content: str
    word_count: int


def decode_txt_bytes(raw: bytes) -> str:
    if raw.startswith(b"\xef\xbb\xbf"):
        return raw[3:].decode("utf-8", errors="replace")
    if raw.startswith(b"\xff\xfe"):
        return raw[2:].decode("utf-16-le", errors="replace")
    if raw.startswith(b"\xfe\xff"):
        return raw[2:].decode("utf-16-be", errors="replace")
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return raw.decode("gb18030", errors="replace")


def _parse_tomato_txt_chapters(text: str) -> list[ParsedChapter] | None:
    """优先按 tomato-novel-downloader 的明确分隔线精确切章，彻底避免误切正文句子。"""
    hdr = TOMATO_HEADER_SEP_RE.search(text[:10000])
    if not hdr:
        return None
    body_text = text[hdr.end() :]
    if len(TOMATO_CHAPTER_SEP_RE.findall(body_text)) < 3:
        return None

    chapters: list[ParsedChapter] = []
    for blk in TOMATO_CHAPTER_SEP_RE.split(body_text):
        blk = blk.strip()
        if not blk:
            continue
        lines = blk.split("\n")
        idx = 0
        while idx < len(lines) and not lines[idx].strip():
            idx += 1
        # 跳过章节前的独立卷标行（如「【第一卷：我听到了你们】」），前提是后面仍有标题行
        while (
            idx + 1 < len(lines)
            and VOLUME_BANNER_RE.match(lines[idx].strip())
            and any(ln.strip() for ln in lines[idx + 1 :])
        ):
            idx += 1
            while idx < len(lines) and not lines[idx].strip():
                idx += 1
        if idx >= len(lines):
            continue
        title = lines[idx].strip()
        body = "\n".join(lines[idx + 1 :]).strip()
        if not title and not body:
            continue
        chapters.append(ParsedChapter(len(chapters) + 1, title or f"第 {len(chapters) + 1} 章", body, len(body)))
    return chapters or None


def parse_txt_chapters(raw: bytes) -> list[ParsedChapter]:
    text = decode_txt_bytes(raw).replace("\ufeff", "").replace("\r\n", "\n").replace("\r", "\n")

    # 1. 优先识别 tomato-novel-downloader 标准分隔线格式（100% 与官方目录对齐）
    tomato_chapters = _parse_tomato_txt_chapters(text)
    if tomato_chapters:
        return tomato_chapters

    # 2. 通用 TXT：优先使用严格「第X章/回/节/卷」标题；若能识别出 >= 3 章，则绝不误切正文中的「1. xxx」列表
    matches = [m for m in STANDARD_CHAPTER_RE.finditer(text) if len(m.group(0).strip()) <= 50]
    if len(matches) < 3:
        numeric_matches = list(NUMERIC_CHAPTER_RE.finditer(text))
        if len(numeric_matches) > len(matches):
            matches = numeric_matches

    chapters: list[ParsedChapter] = []
    if not matches:
        body = text.strip()
        if body:
            chapters.append(ParsedChapter(1, "正文", body, len(body)))
        return chapters

    for idx, m in enumerate(matches):
        title = m.group(0).strip()
        start = m.end()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(text)
        body = text[start:end].strip()
        # 跳过紧贴下一章、本身无正文的纯卷标行（如「第1卷\n第1章」）
        if not body and re.match(
            r"^第[ \t\u3000]*[0-9零一二三四五六七八九十百千万两〇]+[ \t\u3000]*卷(?:$|[ \t\u3000：:、·\-—（(\[【])",
            title,
        ):
            continue
        chapters.append(ParsedChapter(len(chapters) + 1, title, body, len(body)))
    return chapters


def _xhtml_to_text(xhtml: str) -> tuple[str, str]:
    title_match = re.search(r"<h[1-3][^>]*>(.*?)</h[1-3]>", xhtml, re.IGNORECASE | re.DOTALL)
    heading = html.unescape(TAG_RE.sub("", title_match.group(1))).strip() if title_match else ""
    body_match = re.search(r"<body[^>]*>(.*)</body>", xhtml, re.IGNORECASE | re.DOTALL)
    inner = body_match.group(1) if body_match else xhtml
    inner = re.sub(r"<script[\s\S]*?</script>", "", inner, flags=re.IGNORECASE)
    inner = re.sub(r"<style[\s\S]*?</style>", "", inner, flags=re.IGNORECASE)
    text = BLOCK_BREAK_RE.sub("\n", inner)
    text = html.unescape(TAG_RE.sub("", text))
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    return heading, "\n\n".join(lines)


def parse_epub_chapters(raw: bytes) -> list[ParsedChapter]:
    chapters: list[ParsedChapter] = []
    with zipfile.ZipFile(io.BytesIO(raw), "r") as zf:
        opf_path = ""
        if "META-INF/container.xml" in zf.namelist():
            croot = ET.fromstring(zf.read("META-INF/container.xml"))
            for elem in croot.iter():
                if elem.tag.endswith("rootfile") and elem.attrib.get("full-path"):
                    opf_path = elem.attrib["full-path"]
                    break

        ordered_files: list[str] = []
        if opf_path and opf_path in zf.namelist():
            opf_dir = opf_path.rsplit("/", 1)[0] + "/" if "/" in opf_path else ""
            oroot = ET.fromstring(zf.read(opf_path))
            manifest: dict[str, str] = {}
            for item in oroot.iter():
                if item.tag.endswith("item") and item.attrib.get("id") and item.attrib.get("href"):
                    manifest[item.attrib["id"]] = opf_dir + item.attrib["href"]
            for ref in oroot.iter():
                if ref.tag.endswith("itemref") and ref.attrib.get("idref") in manifest:
                    ordered_files.append(manifest[ref.attrib["idref"]])

        if not ordered_files:
            ordered_files = sorted(
                n for n in zf.namelist() if n.lower().endswith((".xhtml", ".html", ".htm"))
            )

        idx = 1
        for path in ordered_files:
            if path not in zf.namelist():
                continue
            raw_html = zf.read(path).decode("utf-8", errors="replace")
            heading, body = _xhtml_to_text(raw_html)
            if len(body) < 15:
                continue
            title = heading or f"第 {idx} 章"
            chapters.append(ParsedChapter(idx, title, body, len(body)))
            idx += 1

    return chapters


def parse_novel_file(raw: bytes, fmt: str) -> list[ParsedChapter]:
    if fmt.lower() == "epub":
        return parse_epub_chapters(raw)
    return parse_txt_chapters(raw)
