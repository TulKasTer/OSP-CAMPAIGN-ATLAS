"""6-stage source ingestion and Markdown normalization service (URL/HTML/PDF -> Markdown)."""

from __future__ import annotations

import datetime
import gzip
import hashlib
import html as html_lib
import io
import re
import urllib.error
import urllib.request
import zlib
from dataclasses import dataclass
from html.parser import HTMLParser
from typing import Any


def _default_max_chars() -> int:
    try:
        from django.conf import settings

        if settings.configured:
            return int(getattr(settings, "ATLAS_SOURCE_MAX_CHARS", 24000))
    except Exception:
        pass
    return 24000


def _default_fetch_timeout() -> int:
    try:
        from django.conf import settings

        if settings.configured:
            return int(getattr(settings, "ATLAS_SOURCE_FETCH_TIMEOUT", 20))
    except Exception:
        pass
    return 20


MAX_NORMALIZED_CHARS = 24000


@dataclass
class ExtractedSourceMetadata:
    url: str
    title: str
    publisher: str
    author: str
    published_date: str
    retrieved_at_utc: str
    sha256_hash: str


@dataclass
class ExtractedSourceDocument:
    metadata: ExtractedSourceMetadata
    markdown_text: str
    raw_content: str
    extractor_used: str


class _HTMLToMarkdownParser(HTMLParser):
    """Lightweight deterministic HTML-to-Markdown converter."""

    _SKIP_TAGS = {"script", "style", "noscript", "svg", "nav", "footer", "header", "aside"}

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._chunks: list[str] = []
        self._skip_depth = 0
        self._list_depth = 0
        self._active_link_href: str | None = None
        self._active_link_text: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag = tag.lower()
        if tag in self._SKIP_TAGS:
            self._skip_depth += 1
            return
        if self._skip_depth > 0:
            return

        attr_map = dict(attrs)
        if tag in {"h1", "h2", "h3", "h4", "h5", "h6"}:
            level = int(tag[1])
            self._chunks.append(f"\n\n{'#' * level} ")
        elif tag in {"p", "div", "section", "article"}:
            self._chunks.append("\n\n")
        elif tag == "br":
            self._chunks.append("\n")
        elif tag == "blockquote":
            self._chunks.append("\n\n> ")
        elif tag in {"ul", "ol"}:
            self._list_depth += 1
            self._chunks.append("\n")
        elif tag == "li":
            indent = "  " * max(self._list_depth - 1, 0)
            self._chunks.append(f"\n{indent}- ")
        elif tag in {"strong", "b"}:
            self._chunks.append("**")
        elif tag in {"em", "i"}:
            self._chunks.append("*")
        elif tag == "code":
            self._chunks.append("`")
        elif tag == "pre":
            self._chunks.append("\n\n```\n")
        elif tag == "tr":
            self._chunks.append("\n| ")
        elif tag in {"td", "th"}:
            self._chunks.append("")
        elif tag == "a":
            href = (attr_map.get("href") or "").strip()
            if href and not href.startswith(("javascript:", "#")):
                self._active_link_href = href
                self._active_link_text = []

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        if tag in self._SKIP_TAGS:
            self._skip_depth = max(0, self._skip_depth - 1)
            return
        if self._skip_depth > 0:
            return

        if tag in {"h1", "h2", "h3", "h4", "h5", "h6", "p", "blockquote"}:
            self._chunks.append("\n\n")
        elif tag in {"ul", "ol"}:
            self._list_depth = max(0, self._list_depth - 1)
            self._chunks.append("\n")
        elif tag in {"strong", "b"}:
            self._chunks.append("**")
        elif tag in {"em", "i"}:
            self._chunks.append("*")
        elif tag == "code":
            self._chunks.append("`")
        elif tag == "pre":
            self._chunks.append("\n```\n\n")
        elif tag in {"td", "th"}:
            self._chunks.append(" | ")
        elif tag == "a" and self._active_link_href is not None:
            label = re.sub(r"\s+", " ", "".join(self._active_link_text)).strip()
            if label:
                self._chunks.append(f"[{label}]({self._active_link_href})")
            self._active_link_href = None
            self._active_link_text = []

    def handle_data(self, data: str) -> None:
        if self._skip_depth > 0:
            return
        if self._active_link_href is not None:
            self._active_link_text.append(data)
        else:
            self._chunks.append(data)

    def get_markdown(self) -> str:
        return "".join(self._chunks)


def _extract_meta_tag(raw_html: str, names: list[str]) -> str:
    for name in names:
        escaped = re.escape(name)
        pattern = rf'<meta[^>]+(?:property|name)=["\']{escaped}["\'][^>]+content=["\']([^"\']+)["\']'
        match = re.search(pattern, raw_html, re.IGNORECASE)
        if not match:
            pattern_inv = rf'<meta[^>]+content=["\']([^"\']+)["\'][^>]+(?:property|name)=["\']{escaped}["\']'
            match = re.search(pattern_inv, raw_html, re.IGNORECASE)
        if match and match.group(1).strip():
            return html_lib.unescape(match.group(1).strip())
    return "Not specified"


def _select_main_html_fragment(raw_html: str) -> str:
    for tag in ("article", "main"):
        match = re.search(rf"<{tag}[^>]*>(.*?)</{tag}>", raw_html, re.IGNORECASE | re.DOTALL)
        if match and len(match.group(1).strip()) > 200:
            return match.group(1)
    body_match = re.search(r"<body[^>]*>(.*?)</body>", raw_html, re.IGNORECASE | re.DOTALL)
    return body_match.group(1) if body_match else raw_html


def html_to_markdown(raw_html: str) -> tuple[str, str]:
    """Stages 3-4: Extract main HTML content and convert to Markdown (Trafilatura -> built-in)."""
    try:
        import trafilatura  # type: ignore

        extracted = trafilatura.extract(
            raw_html,
            output_format="markdown",
            include_links=True,
            include_tables=True,
            favor_precision=True,
        )
        if extracted and extracted.strip():
            return extracted.strip(), "trafilatura"
    except Exception:
        pass

    fragment = _select_main_html_fragment(raw_html)
    parser = _HTMLToMarkdownParser()
    parser.feed(fragment)
    parser.close()
    return parser.get_markdown(), "html_markdown_builtin"


def _unescape_pdf_string(raw: bytes) -> str:
    text_bytes = bytearray()
    i = 0
    while i < len(raw):
        ch = raw[i]
        if ch == 0x5C and i + 1 < len(raw):
            nxt = raw[i + 1]
            escapes = {
                ord("n"): 10,
                ord("r"): 13,
                ord("t"): 9,
                ord("b"): 8,
                ord("f"): 12,
                ord("("): 40,
                ord(")"): 41,
                ord("\\"): 92,
            }
            if nxt in escapes:
                text_bytes.append(escapes[nxt])
                i += 2
                continue
            if 48 <= nxt <= 55:
                oct_digits = raw[i + 1 : i + 4]
                oct_match = re.match(rb"[0-7]{1,3}", oct_digits)
                if oct_match:
                    text_bytes.append(int(oct_match.group(0), 8) & 0xFF)
                    i += 1 + len(oct_match.group(0))
                    continue
        text_bytes.append(ch)
        i += 1

    raw_bytes = bytes(text_bytes)
    if raw_bytes.startswith(b"\xfe\xff"):
        return raw_bytes[2:].decode("utf-16-be", errors="ignore")
    try:
        return raw_bytes.decode("utf-8")
    except UnicodeDecodeError:
        return raw_bytes.decode("latin-1", errors="ignore")


def _extract_pdf_operators(stream_bytes: bytes) -> list[str]:
    pieces: list[str] = []
    # Match string literals inside BT/ET text blocks or standalone Tj/TJ commands
    for match in re.finditer(rb"\(((?:\\.|[^\\()])*)\)\s*(?:Tj|'|\"|\s)", stream_bytes):
        decoded = _unescape_pdf_string(match.group(1)).strip()
        if decoded:
            pieces.append(decoded)
    return pieces


def extract_text_from_pdf_bytes(pdf_bytes: bytes) -> tuple[str, str]:
    """Extract readable text from PDF bytes using pypdf/pymupdf when present or built-in stream parser."""
    for lib_name in ("pypdf", "PyPDF2"):
        try:
            module = __import__(lib_name)
            reader = module.PdfReader(io.BytesIO(pdf_bytes))
            pages_md = []
            for idx, page in enumerate(reader.pages, start=1):
                page_text = (page.extract_text() or "").strip()
                if page_text:
                    pages_md.append(f"## Page {idx}\n\n{page_text}")
            if pages_md:
                return "\n\n".join(pages_md), lib_name
        except Exception:
            pass

    try:
        import fitz  # type: ignore

        doc = fitz.open(stream=pdf_bytes, filetype="pdf")
        pages_md = []
        for idx, page in enumerate(doc, start=1):
            page_text = (page.get_text("text") or "").strip()
            if page_text:
                pages_md.append(f"## Page {idx}\n\n{page_text}")
        if pages_md:
            return "\n\n".join(pages_md), "pymupdf"
    except Exception:
        pass

    # Built-in PDF stream extractor supporting FlateDecode compressed and uncompressed text streams
    collected_lines: list[str] = []
    for match in re.finditer(rb"stream\r?\n(.*?)\r?\nendstream", pdf_bytes, re.DOTALL):
        raw_stream = match.group(1)
        decompressed = raw_stream
        try:
            decompressed = zlib.decompress(raw_stream)
        except zlib.error:
            try:
                decompressed = zlib.decompress(raw_stream.strip())
            except zlib.error:
                decompressed = raw_stream
        tokens = _extract_pdf_operators(decompressed)
        if tokens:
            collected_lines.append(" ".join(tokens))

    if not collected_lines:
        collected_lines = _extract_pdf_operators(pdf_bytes)

    if collected_lines:
        return "\n\n".join(collected_lines), "builtin_pdf_parser"

    ascii_fallback = re.findall(rb"[A-Za-z0-9][A-Za-z0-9 ,.;:()'\"/?!-]{15,}", pdf_bytes)
    text = "\n".join(chunk.decode("latin-1", errors="ignore") for chunk in ascii_fallback)
    return text.strip(), "builtin_pdf_ascii"


def normalize_markdown(
    markdown_body: str,
    *,
    metadata: ExtractedSourceMetadata | None = None,
    max_chars: int | None = None,
) -> str:
    """Stage 5: Normalize whitespace, attach source header, and bound size for LLM prompts."""
    if max_chars is None:
        max_chars = _default_max_chars()
    lines = []
    for raw_line in (markdown_body or "").splitlines():
        line = re.sub(r"[ \t]+", " ", raw_line).rstrip()
        if line == "" and (not lines or lines[-1] == ""):
            continue
        lines.append(line)

    body = "\n".join(lines).strip()
    body = re.sub(r"\n{3,}", "\n\n", body)

    header_lines: list[str] = []
    if metadata is not None:
        if metadata.title and metadata.title != "Not specified":
            header_lines.append(f"# {metadata.title}")
        if metadata.url:
            header_lines.append(f"- **Source URL:** {metadata.url}")
        if metadata.publisher and metadata.publisher != "Not specified":
            header_lines.append(f"- **Publisher:** {metadata.publisher}")
        if metadata.published_date and metadata.published_date != "Not specified":
            header_lines.append(f"- **Published Date:** {metadata.published_date}")
        if metadata.sha256_hash:
            header_lines.append(f"- **SHA-256:** {metadata.sha256_hash}")

    combined = "\n".join(header_lines) + ("\n\n" if header_lines and body else "") + body
    combined = combined.strip()

    if len(combined) > max_chars:
        cutoff = combined.rfind("\n\n", 0, max_chars - 80)
        if cutoff < max_chars // 2:
            cutoff = max_chars - 80
        combined = combined[:cutoff].rstrip() + "\n\n[Content normalized and truncated to size limit]"
    return combined


def extract_source_document(
    *,
    url: str = "",
    file_bytes: bytes | None = None,
    filename: str = "",
    raw_text: str = "",
    timeout: int | None = None,
    max_chars: int | None = None,
) -> ExtractedSourceDocument:
    """Execute full 6-stage normalized extraction (URL/PDF/HTML/Text -> Normalized Markdown)."""
    if timeout is None:
        timeout = _default_fetch_timeout()
    if max_chars is None:
        max_chars = _default_max_chars()
    retrieved_at = datetime.datetime.now(datetime.timezone.utc).isoformat()
    safe_url = (url or "").strip()

    if file_bytes is not None:
        sha256 = hashlib.sha256(file_bytes).hexdigest()
        lower_name = (filename or "").lower()
        if lower_name.endswith(".pdf") or file_bytes[:4] == b"%PDF":
            extracted_md, used = extract_text_from_pdf_bytes(file_bytes)
            title = filename.rsplit(".", 1)[0] if "." in filename else filename
            meta = ExtractedSourceMetadata(
                url=safe_url,
                title=title or "Uploaded PDF Document",
                publisher="Not specified",
                author="Not specified",
                published_date="Not specified",
                retrieved_at_utc=retrieved_at,
                sha256_hash=sha256,
            )
            return ExtractedSourceDocument(
                metadata=meta,
                markdown_text=normalize_markdown(extracted_md, metadata=meta, max_chars=max_chars),
                raw_content=extracted_md,
                extractor_used=used,
            )

        decoded = file_bytes.decode("utf-8", errors="replace")
        if lower_name.endswith((".html", ".htm")):
            extracted_md, used = html_to_markdown(decoded)
        else:
            extracted_md, used = decoded, "plain_text_upload"
        meta = ExtractedSourceMetadata(
            url=safe_url,
            title=filename or "Uploaded Source Document",
            publisher="Not specified",
            author="Not specified",
            published_date="Not specified",
            retrieved_at_utc=retrieved_at,
            sha256_hash=sha256,
        )
        return ExtractedSourceDocument(
            metadata=meta,
            markdown_text=normalize_markdown(extracted_md, metadata=meta, max_chars=max_chars),
            raw_content=decoded,
            extractor_used=used,
        )

    if raw_text and raw_text.strip():
        raw_bytes = raw_text.encode("utf-8")
        meta = ExtractedSourceMetadata(
            url=safe_url,
            title="Not specified",
            publisher="Not specified",
            author="Not specified",
            published_date="Not specified",
            retrieved_at_utc=retrieved_at,
            sha256_hash=hashlib.sha256(raw_bytes).hexdigest(),
        )
        return ExtractedSourceDocument(
            metadata=meta,
            markdown_text=normalize_markdown(raw_text, metadata=meta, max_chars=max_chars),
            raw_content=raw_text,
            extractor_used="direct_text",
        )

    if not safe_url:
        raise ValueError("A source URL, uploaded file, or text excerpt is required.")

    req = urllib.request.Request(
        safe_url,
        headers={
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36"
            ),
            "Accept-Encoding": "gzip, identity",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as response:
        content_bytes = response.read()
        encoding_hdr = (response.headers.get("Content-Encoding") or "").lower()
        content_type = (response.headers.get("Content-Type") or "").lower()
        if "gzip" in encoding_hdr or content_bytes[:2] == b"\x1f\x8b":
            try:
                content_bytes = gzip.decompress(content_bytes)
            except OSError:
                pass

    sha256 = hashlib.sha256(content_bytes).hexdigest()
    if "pdf" in content_type or safe_url.lower().endswith(".pdf") or content_bytes[:4] == b"%PDF":
        extracted_md, used = extract_text_from_pdf_bytes(content_bytes)
        meta = ExtractedSourceMetadata(
            url=safe_url,
            title=safe_url.rstrip("/").split("/")[-1] or "PDF Report",
            publisher="Not specified",
            author="Not specified",
            published_date="Not specified",
            retrieved_at_utc=retrieved_at,
            sha256_hash=sha256,
        )
        return ExtractedSourceDocument(
            metadata=meta,
            markdown_text=normalize_markdown(extracted_md, metadata=meta, max_chars=max_chars),
            raw_content=extracted_md,
            extractor_used=used,
        )

    raw_html = content_bytes.decode("utf-8", errors="ignore")
    title_match = re.search(r"<title[^>]*>(.*?)</title>", raw_html, re.IGNORECASE | re.DOTALL)
    title = (
        html_lib.unescape(re.sub(r"\s+", " ", title_match.group(1)).strip())
        if title_match and title_match.group(1).strip()
        else _extract_meta_tag(raw_html, ["og:title", "twitter:title"])
    )
    publisher = _extract_meta_tag(raw_html, ["og:site_name", "publisher", "application-name"])
    author = _extract_meta_tag(raw_html, ["author", "article:author", "dc.creator"])
    published_date = _extract_meta_tag(
        raw_html,
        ["article:published_time", "pubdate", "publishdate", "date", "dc.date"],
    )
    meta = ExtractedSourceMetadata(
        url=safe_url,
        title=title,
        publisher=publisher,
        author=author,
        published_date=published_date,
        retrieved_at_utc=retrieved_at,
        sha256_hash=sha256,
    )
    extracted_md, used = html_to_markdown(raw_html)
    return ExtractedSourceDocument(
        metadata=meta,
        markdown_text=normalize_markdown(extracted_md, metadata=meta, max_chars=max_chars),
        raw_content=raw_html,
        extractor_used=used,
    )
