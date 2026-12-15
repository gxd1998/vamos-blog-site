from __future__ import annotations

import html
import io
import re
import xml.etree.ElementTree as ET
import zipfile
from dataclasses import dataclass

# 标准中文章节标题（第X章/回/节，含可选番外/序章/楔子/尾声）
STANDARD_CHAPTER_RE = re.compile(
    r"^[\u3000 \t\ufeff]*(?:第[ \t\u3000]*[0-9零一二三四五六七八九十百千万两]+[ \t\u3000]*[章回节卷][：: \t\u3000]*[^\n]*"
    r"|(?:序章|楔子|引子|尾声|终章|番外(?:[ \t\u3000：:0-9一二三四五六七八九十]+)?)[：: \t\u3000]*[^\n]*)$",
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


def parse_txt_chapters(raw: bytes) -> list[ParsedChapter]:
    text = decode_txt_bytes(raw).replace("\ufeff", "").replace("\r\n", "\n").replace("\r", "\n")

    # 优先使用标准「第X章/回/节」标题；若能识别出 >= 3 章，则绝不误切正文中的「1. xxx」列表
    matches = list(STANDARD_CHAPTER_RE.finditer(text))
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
        chapters.append(ParsedChapter(idx + 1, title, body, len(body)))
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
