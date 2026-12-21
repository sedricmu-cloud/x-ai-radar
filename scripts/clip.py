#!/usr/bin/env python3
"""
Clean Long-Article Web Clipper (Zero External Dependencies).

Fetches any English or Chinese blog / Substack / essay / article URL, extracts
the main readable body into clean Markdown, and saves it into:
  sources/clippings/YYYY-MM-DD-<slug>.md

Usage:
  python scripts/clip.py https://example.com/article
  python scripts/clip.py <url> --slug my-custom-name
  python scripts/clip.py <url> --proxy http://127.0.0.1:7890
"""

from __future__ import annotations

import argparse
import datetime as dt
import html
import os
import re
import ssl
import sys
import urllib.parse
import urllib.request
from html.parser import HTMLParser
from pathlib import Path
from typing import List, Optional, Tuple

ROOT_DIR = Path(__file__).resolve().parent.parent
CLIPPINGS_DIR = ROOT_DIR / "sources" / "clippings"

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/131.0.0.0 Safari/537.36"
)


class Redirect308Handler(urllib.request.HTTPRedirectHandler):
    def http_error_308(self, req, fp, code, msg, headers):
        return self.http_error_302(req, fp, code, msg, headers)


class ArticleExtractor(HTMLParser):
    """Lightweight HTML -> Markdown extractor focusing on article/main content."""

    SKIP_TAGS = {"script", "style", "noscript", "svg", "iframe", "nav", "footer", "aside", "form", "button"}
    BLOCK_TAGS = {"p", "div", "section", "article", "blockquote", "li", "tr", "pre"}
    HEADING_TAGS = {"h1", "h2", "h3", "h4"}

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.in_title = False
        self.page_title = ""
        self.og_title = ""
        self.og_desc = ""
        self.skip_depth = 0
        self.article_depth = 0
        self.has_article_tag = False
        self.article_chunks: List[str] = []
        self.all_chunks: List[str] = []
        self.in_code = False

    def _emit(self, text: str) -> None:
        self.all_chunks.append(text)
        if self.article_depth > 0:
            self.article_chunks.append(text)

    def handle_starttag(self, tag: str, attrs: List[Tuple[str, Optional[str]]]) -> None:
        t = tag.lower()
        attr_map = {k.lower(): (v or "") for k, v in attrs}

        if t == "meta":
            prop = attr_map.get("property", "").lower()
            name = attr_map.get("name", "").lower()
            content = attr_map.get("content", "").strip()
            if prop == "og:title" and content and not self.og_title:
                self.og_title = content
            elif (prop == "og:description" or name == "description") and content and not self.og_desc:
                self.og_desc = content
            return

        if t == "title":
            self.in_title = True
            return

        if t in self.SKIP_TAGS:
            self.skip_depth += 1
            return

        if self.skip_depth > 0:
            return

        cls = attr_map.get("class", "").lower()
        # Treat <article>, <main>, or Substack/blog body containers as primary content
        if t in ("article", "main") or any(k in cls for k in ("available-content", "post-content", "entry-content", "article-body", "prose")):
            self.has_article_tag = True
            self.article_depth += 1

        if t in self.HEADING_TAGS:
            lvl = int(t[1])
            self._emit(f"\n\n{'#' * lvl} ")
        elif t == "li":
            self._emit("\n- ")
        elif t == "blockquote":
            self._emit("\n\n> ")
        elif t == "br":
            self._emit("\n")
        elif t == "pre":
            self.in_code = True
            self._emit("\n\n```\n")
        elif t == "p":
            self._emit("\n\n")

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t == "title":
            self.in_title = False
            return
        if t in self.SKIP_TAGS:
            if self.skip_depth > 0:
                self.skip_depth -= 1
            return
        if self.skip_depth > 0:
            return
        if t == "pre":
            self.in_code = False
            self._emit("\n```\n\n")
        elif t in self.HEADING_TAGS:
            self._emit("\n\n")
        elif t in ("p", "blockquote"):
            self._emit("\n")
        if t in ("article", "main") and self.article_depth > 0:
            self.article_depth -= 1

    def handle_data(self, data: str) -> None:
        if self.in_title:
            self.page_title += data
            return
        if self.skip_depth > 0:
            return
        if not self.in_code:
            data = re.sub(r"[ \t\r\n]+", " ", data)
        if data:
            self._emit(data)

    def get_markdown(self) -> Tuple[str, str]:
        title = html.unescape(self.og_title or self.page_title).strip()
        chunks = self.article_chunks if (self.has_article_tag and len("".join(self.article_chunks)) > 600) else self.all_chunks
        raw = "".join(chunks)
        # Clean up excessive blank lines and trailing whitespace
        lines = [ln.strip() for ln in raw.splitlines()]
        cleaned: List[str] = []
        blank_run = 0
        for ln in lines:
            if not ln:
                blank_run += 1
                if blank_run <= 1:
                    cleaned.append("")
            else:
                blank_run = 0
                # Drop tiny standalone UI noise lines
                if ln.lower() in ("subscribe", "sign in", "share", "copy link", "comments", "like", "restack"):
                    continue
                cleaned.append(ln)
        body = "\n".join(cleaned).strip()
        return (title, body)


def make_slug(title: str, url: str) -> str:
    base = title or urllib.parse.urlparse(url).path.strip("/").split("/")[-1] or "article"
    slug = re.sub(r"[^a-zA-Z0-9\u4e00-\u9fff]+", "-", base.lower()).strip("-")
    return slug[:50] or "article"


def fetch_url(url: str, proxy: str = "") -> str:
    handlers = [Redirect308Handler()]
    effective_proxy = proxy or os.environ.get("HTTPS_PROXY") or os.environ.get("HTTP_PROXY") or ""
    if effective_proxy:
        handlers.append(urllib.request.ProxyHandler({"http": effective_proxy, "https": effective_proxy}))
    ctx = ssl.create_default_context()
    handlers.append(urllib.request.HTTPSHandler(context=ctx))
    opener = urllib.request.build_opener(*handlers)
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9,zh-CN;q=0.8",
        },
    )
    with opener.open(req, timeout=18) as resp:
        raw = resp.read()
        charset = resp.headers.get_content_charset() or "utf-8"
        return raw.decode(charset, errors="replace")


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(description="Clip a web article into sources/clippings/ as clean Markdown.")
    parser.add_argument("url", help="Article URL to clip")
    parser.add_argument("--slug", default="", help="Optional output filename slug")
    parser.add_argument("--proxy", default="", help="Optional HTTP/HTTPS proxy URL")
    parser.add_argument("--max-chars", type=int, default=30000, help="Max body characters to save (default: 30000)")
    args = parser.parse_args()

    try:
        raw_html = fetch_url(args.url, args.proxy)
    except Exception as exc:
        print(f"[ERROR] Failed to fetch URL: {exc}")
        return 1

    ext = ArticleExtractor()
    ext.feed(raw_html)
    title, body = ext.get_markdown()
    if len(body) < 200:
        print(f"[WARN] Extracted body is very short ({len(body)} chars). The page may be paywalled or JS-only.")
    if len(body) > args.max_chars:
        body = body[: args.max_chars].rstrip() + "\n\n...[truncated]..."

    CLIPPINGS_DIR.mkdir(parents=True, exist_ok=True)
    day_tag = dt.datetime.now().strftime("%Y-%m-%d")
    slug = args.slug or make_slug(title, args.url)
    out_path = CLIPPINGS_DIR / f"{day_tag}-{slug}.md"

    md = (
        f"# {title or slug}\n\n"
        f"- **Source URL**: {args.url}\n"
        f"- **Clipped At**: {dt.datetime.now().strftime('%Y-%m-%d %H:%M')}\n"
        f"- **Extracted Length**: {len(body)} chars\n"
        + (f"- **Summary**: {ext.og_desc}\n" if ext.og_desc else "")
        + "\n---\n\n"
        + body
        + "\n"
    )
    out_path.write_text(md, encoding="utf-8")
    print(f"[OK] Clipped article saved to: {out_path}")
    print(f"     Title : {title}")
    print(f"     Length: {len(body)} chars")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
