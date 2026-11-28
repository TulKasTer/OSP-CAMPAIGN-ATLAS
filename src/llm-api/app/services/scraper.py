"""Web scraping, HTML/Markdown extraction (Trafilatura/built-in), and SHA-256 source metadata service."""

from __future__ import annotations

import datetime
import gzip
import hashlib
import html as html_lib
import re
import urllib.request
from dataclasses import dataclass
from html.parser import HTMLParser

from ..schemas.common import SourceMetadata

MAX_NORMALIZED_MARKDOWN_CHARS = 24000


@dataclass
class FetchedSourceDocument:
    """Container for fetched web page metadata and normalized Markdown content."""

    metadata: SourceMetadata
    extracted_text: str
    raw_html: str


class _MarkdownHTMLParser(HTMLParser):
    _SKIP_TAGS = {"script", "style", "noscript", "svg", "nav", "footer", "header", "aside"}

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._parts: list[str] = []
        self._skip_depth = 0
        self._list_depth = 0
        self._link_href: str | None = None
        self._link_text: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag = tag.lower()
        if tag in self._SKIP_TAGS:
            self._skip_depth += 1
            return
        if self._skip_depth > 0:
            return
        attr_map = dict(attrs)
        if tag in {"h1", "h2", "h3", "h4", "h5", "h6"}:
            self._parts.append(f"\n\n{'#' * int(tag[1])} ")
        elif tag in {"p", "div", "section", "article"}:
            self._parts.append("\n\n")
        elif tag == "br":
            self._parts.append("\n")
        elif tag == "blockquote":
            self._parts.append("\n\n> ")
        elif tag in {"ul", "ol"}:
            self._list_depth += 1
            self._parts.append("\n")
        elif tag == "li":
            self._parts.append(f"\n{'  ' * max(self._list_depth - 1, 0)}- ")
        elif tag in {"strong", "b"}:
            self._parts.append("**")
        elif tag in {"em", "i"}:
            self._parts.append("*")
        elif tag == "code":
            self._parts.append("`")
        elif tag == "a":
            href = (attr_map.get("href") or "").strip()
            if href and not href.startswith(("javascript:", "#")):
                self._link_href = href
                self._link_text = []

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        if tag in self._SKIP_TAGS:
            self._skip_depth = max(0, self._skip_depth - 1)
            return
        if self._skip_depth > 0:
            return
        if tag in {"h1", "h2", "h3", "h4", "h5", "h6", "p", "blockquote"}:
            self._parts.append("\n\n")
        elif tag in {"ul", "ol"}:
            self._list_depth = max(0, self._list_depth - 1)
            self._parts.append("\n")
        elif tag in {"strong", "b"}:
            self._parts.append("**")
        elif tag in {"em", "i"}:
            self._parts.append("*")
        elif tag == "code":
            self._parts.append("`")
        elif tag == "a" and self._link_href is not None:
            label = re.sub(r"\s+", " ", "".join(self._link_text)).strip()
            if label:
                self._parts.append(f"[{label}]({self._link_href})")
            self._link_href = None
            self._link_text = []

    def handle_data(self, data: str) -> None:
        if self._skip_depth > 0:
            return
        if self._link_href is not None:
            self._link_text.append(data)
        else:
            self._parts.append(data)

    def markdown(self) -> str:
        return "".join(self._parts)


def normalize_markdown_text(markdown_body: str, max_chars: int = MAX_NORMALIZED_MARKDOWN_CHARS) -> str:
    """Normalize Markdown whitespace/blank lines and enforce prompt size limits."""
    lines = []
    for raw_line in markdown_body.splitlines():
        line = re.sub(r"[ \t]+", " ", raw_line).rstrip()
        if line == "" and (not lines or lines[-1] == ""):
            continue
        lines.append(line)
    normalized = re.sub(r"\n{3,}", "\n\n", "\n".join(lines).strip())
    if len(normalized) > max_chars:
        cut = normalized.rfind("\n\n", 0, max_chars - 80)
        if cut < max_chars // 2:
            cut = max_chars - 80
        normalized = normalized[:cut].rstrip() + "\n\n[Normalized content truncated to size limit]"
    return normalized


def extract_text_from_html(raw_html: str) -> str:
    """Extract main content from raw HTML and convert to normalized Markdown (Trafilatura -> built-in)."""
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
            return normalize_markdown_text(extracted)
    except Exception:
        pass

    main_fragment = raw_html
    for tag in ("article", "main"):
        match = re.search(rf"<{tag}[^>]*>(.*?)</{tag}>", raw_html, re.IGNORECASE | re.DOTALL)
        if match and len(match.group(1).strip()) > 200:
            main_fragment = match.group(1)
            break

    parser = _MarkdownHTMLParser()
    parser.feed(main_fragment)
    parser.close()
    return normalize_markdown_text(parser.markdown())


def _extract_meta_tag(raw_html: str, names: list[str]) -> str:
    """Extract content from a meta tag matching any of the given property/name attributes."""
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


def fetch_url_content_and_metadata(url: str, timeout: int = 30) -> FetchedSourceDocument:
    """Download a URL, compute its SHA-256 hash, extract metadata and normalized Markdown text."""
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36"
            ),
            "Accept-Encoding": "gzip, identity",
        },
    )

    with urllib.request.urlopen(request, timeout=timeout) as response:
        content_bytes = response.read()
        encoding_hdr = (response.headers.get("Content-Encoding") or "").lower()
        if "gzip" in encoding_hdr or content_bytes[:2] == b"\x1f\x8b":
            try:
                content_bytes = gzip.decompress(content_bytes)
            except OSError:
                pass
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

    metadata = SourceMetadata(
        url=url,
        title=title,
        publisher=publisher,
        author=author,
        published_date=published_date,
        retrieved_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        sha256_hash=hashlib.sha256(content_bytes).hexdigest(),
    )
    extracted_markdown = extract_text_from_html(raw_html)

    return FetchedSourceDocument(
        metadata=metadata,
        extracted_text=extracted_markdown,
        raw_html=raw_html,
    )
