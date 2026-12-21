#!/usr/bin/env python3
"""
English AI Frontier, Big-Lab Official & Indie Business Radar (Zero External Dependencies).

Aggregates and filters high-signal English AI topics from 5 channels:
1. Major AI Labs Official Releases (OpenAI, Anthropic/Claude, Google/Gemini, xAI/Grok, Meta AI, Cursor, DeepSeek)
2. Top English AI Influencers real-time short posts (mapped to X handles for Quote-Tweeting)
3. Indie / AI Monetization & Business cases (Show HN AI, Ben's Bites, Lenny's Newsletter, SaaStr, Product Hunt, TechCrunch AI)
4. Hacker News high-heat AI discussions & trend debates
5. GitHub Breakout user-facing AI tools (strictly filtering out free-API/awesome lists & down-weighting low-level kernels)

Outputs:
- sources/radar/YYYY-MM-DD-radar.md
- sources/radar/YYYY-MM-DD-radar.json
"""

from __future__ import annotations

import argparse
import concurrent.futures
import datetime as dt
import email.utils
import html
import json
import math
import os
import re
import ssl
import sys
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

ROOT_DIR = Path(__file__).resolve().parent.parent
CONFIG_PATH = ROOT_DIR / "config.yaml"
OUTPUT_DIR = ROOT_DIR / "sources" / "radar"

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/131.0.0.0 Safari/537.36"
)

BUSINESS_HINTS = [
    "mrr", "arr", "revenue", "monetiz", "pricing", "saas", "startup",
    "indie", "profit", "customers", "subscription", "business", "market",
    "product hunt", "sales", "billing", "solo founder", "bootstrapped",
    "show hn", "making $", "earned", "side project", "growth", "churn",
    "paywall", "b2c", "agency", "client",
]

TREND_HINTS = [
    "why ", "stop ", "death of", "future of", "bubble", "hype", "myth",
    "benchmark", "lies", "backlash", "opinion", "essay", "truth about",
    "overrated", "underrated", "shift", "prediction", "lessons",
    "what we learned", "hard truth", "losing interest", "year in review",
]

HTML_TAG_RE = re.compile(r"<[^>]+>")
WHITESPACE_RE = re.compile(r"\s+")


def strip_html(raw: str, max_len: int = 300) -> str:
    if not raw:
        return ""
    text = html.unescape(raw)
    text = HTML_TAG_RE.sub(" ", text)
    text = WHITESPACE_RE.sub(" ", text).strip()
    if len(text) > max_len:
        return text[: max_len - 3].rstrip() + "..."
    return text


def default_config() -> Dict[str, Any]:
    return {
        "lookback_hours": 72,
        "lab_lookback_days": 14,
        "max_items_per_source": 12,
        "top_n_output": 25,
        "proxy": "",
        "keywords_high": [
            "ai", "llm", "agent", "agents", "claude", "openai", "gemini",
            "grok", "xai", "gpt", "deepseek", "qwen", "anthropic", "cursor",
            "coding", "vibe coding", "open source", "benchmark", "workflow",
            "automation", "saas", "mrr", "arr", "indie", "monetize", "startup",
            "revenue", "pricing", "solo founder", "product", "video", "voice",
            "model", "codex", "nvidia", "jensen huang", "elon musk", "yann lecun",
            "declaude", "sam altman", "boycott", "backlash",
        ],
        "keywords_exclude": [
            "layoff", "resume", "interview prep", "leetcode", "hr", "politics",
            "election", "nsfw", "18+", "porn", "free ai api", "free api",
            "free models", "free requests", "awesome-free", "awesome-",
            "curated list of", "uncensored", "customer-stories", "decompile",
            "b-rep", "trainium", "nki kernel", "price prediction", "cardano",
            "dogecoin", "shiba inu", "xrp", "motley fool", "stock to buy",
            "incredible news for", "rally to $", "dividend",
        ],
        "keywords_downweight": [
            "lora adapter", "ontology", "cuda", "triton kernel",
            "inference engine", "vllm", "reverse engineering",
            "formal verification", "deterministic simulation", "safeguards",
            "risk assessment", "human oversight", "governance",
            "quantization", "kernel stack", "compiler", "fp4",
        ],
        "hn_enabled": True,
        "hn_min_points": 80,
        "show_hn_enabled": True,
        "show_hn_min_points": 20,
        "gh_enabled": True,
        "gh_min_stars": 150,
        "official_labs": [
            {"name": "OpenAI 官方", "url": "https://openai.com/news/rss.xml", "x_handle": "OpenAI", "weight": 1.55},
            {"name": "Anthropic / Claude 官方", "url": "https://raw.githubusercontent.com/Olshansk/rss-feeds/main/feeds/feed_anthropic_news.xml", "x_handle": "AnthropicAI", "weight": 1.55},
            {"name": "Claude 官方博客", "url": "https://raw.githubusercontent.com/Olshansk/rss-feeds/main/feeds/feed_claude.xml", "x_handle": "claudeai", "weight": 1.50},
            {"name": "Google AI / Gemini 官方", "url": "https://blog.google/technology/ai/rss/", "x_handle": "GoogleDeepMind", "weight": 1.55},
            {"name": "xAI / Grok 官方", "url": "https://raw.githubusercontent.com/Olshansk/rss-feeds/main/feeds/feed_xainews.xml", "x_handle": "xai", "weight": 1.55},
            {"name": "NVIDIA 官方", "url": "https://blogs.nvidia.com/feed/", "x_handle": "nvidia", "weight": 1.55},
            {"name": "Meta AI 官方", "url": "https://raw.githubusercontent.com/Olshansk/rss-feeds/main/feeds/feed_meta_ai.xml", "x_handle": "AIatMeta", "weight": 1.45},
            {"name": "Cursor 官方", "url": "https://raw.githubusercontent.com/Olshansk/rss-feeds/main/feeds/feed_cursor.xml", "x_handle": "cursor_ai", "weight": 1.45},
            {"name": "DeepSeek 官方更新", "url": "https://api-docs.deepseek.com/updates/", "x_handle": "deepseek_ai", "type": "deepseek_html", "weight": 1.55},
        ],
        "titans_drama_feeds": [
            {"name": "马斯克 / xAI / Grok 动态", "url": "https://news.google.com/rss/search?q=(%22Elon+Musk%22+OR+xAI+OR+Grok)+AI+-crypto+-bitcoin+-cardano+-dogecoin+-xrp+-%22price+prediction%22+when:3d&hl=en-US&gl=US&ceid=US:en", "x_handle": "elonmusk", "category": "titan_drama", "weight": 1.50},
            {"name": "黄仁勋 / NVIDIA 动态", "url": "https://news.google.com/rss/search?q=(%22Jensen+Huang%22+OR+NVIDIA)+AI+-stock+-%22motley+fool%22+-%22price+target%22+-dividend+when:3d&hl=en-US&gl=US&ceid=US:en", "x_handle": "nvidia", "category": "titan_drama", "weight": 1.50},
            {"name": "杨立昆 / 大佬交锋与抵制大瓜", "url": "https://news.google.com/rss/search?q=(%22Yann+LeCun%22+OR+deClaude+OR+%22no+claude%22+OR+%22boycott+Claude%22+OR+%22Sam+Altman%22)+AI+when:4d&hl=en-US&gl=US&ceid=US:en", "x_handle": "ylecun", "category": "titan_drama", "weight": 1.55},
            {"name": "大厂突发争议 / 抵制 / 宕机", "url": "https://news.google.com/rss/search?q=(Anthropic+OR+OpenAI+OR+Claude+OR+Gemini+OR+Grok)+(boycott+OR+backlash+OR+declaude+OR+feud+OR+controversy)+when:4d&hl=en-US&gl=US&ceid=US:en", "x_handle": "", "category": "titan_drama", "weight": 1.50},
        ],
        "influencer_feeds": [
            {"name": "Ethan Mollick (@emollick)", "url": "https://bsky.app/profile/emollick.bsky.social/rss", "x_handle": "emollick", "category": "influencer", "weight": 1.55},
            {"name": "Nathan Lambert (@natolambert)", "url": "https://bsky.app/profile/natolambert.bsky.social/rss", "x_handle": "natolambert", "category": "influencer", "weight": 1.50},
            {"name": "Simon Willison (@simonw)", "url": "https://bsky.app/profile/simonwillison.net/rss", "x_handle": "simonw", "category": "influencer", "weight": 1.45},
            {"name": "David Ha / Sakana AI (@hardmaru)", "url": "https://bsky.app/profile/hardmaru.bsky.social/rss", "x_handle": "hardmaru", "category": "influencer", "weight": 1.40},
        ],
        "rss_feeds": [
            {"name": "The Rundown AI", "url": "https://rss.beehiiv.com/feeds/2R3C6Bt5wj.xml", "x_handle": "rowancheung", "category": "frontier", "weight": 1.45},
            {"name": "Ben's Bites", "url": "https://bensbites.substack.com/feed", "x_handle": "bensbitesdaily", "category": "business", "weight": 1.45},
            {"name": "Lenny's Newsletter", "url": "https://www.lennysnewsletter.com/feed", "x_handle": "lennysan", "category": "business", "weight": 1.45},
            {"name": "SaaStr", "url": "https://www.saastr.com/feed/", "x_handle": "jasonlk", "category": "business", "weight": 1.35},
            {"name": "Paul Graham Essays", "url": "https://raw.githubusercontent.com/Olshansk/rss-feeds/main/feeds/feed_paulgraham.xml", "x_handle": "paulg", "category": "business", "weight": 1.50},
            {"name": "Product Hunt", "url": "https://www.producthunt.com/feed", "x_handle": "ProductHunt", "category": "business", "weight": 1.30},
            {"name": "TechCrunch AI", "url": "https://techcrunch.com/category/artificial-intelligence/feed/", "x_handle": "TechCrunch", "category": "business", "weight": 1.25},
            {"name": "Simon Willison Blog", "url": "https://simonwillison.net/atom/everything/", "x_handle": "simonw", "category": "frontier", "weight": 1.40},
            {"name": "Interconnects AI", "url": "https://www.interconnects.ai/feed", "x_handle": "natolambert", "category": "trend", "weight": 1.40},
            {"name": "Latent Space", "url": "https://www.latent.space/feed", "x_handle": "swyx", "category": "trend", "weight": 1.35},
            {"name": "The Verge AI", "url": "https://www.theverge.com/rss/ai-artificial-intelligence/index.xml", "x_handle": "verge", "category": "trend", "weight": 1.25},
        ],
    }


def load_config() -> Dict[str, Any]:
    cfg = default_config()
    cfg_file = CONFIG_PATH if CONFIG_PATH.exists() else (ROOT_DIR / "config.example.yaml")
    if not cfg_file.exists():
        return cfg

    try:
        import yaml  # type: ignore

        raw = yaml.safe_load(cfg_file.read_text(encoding="utf-8")) or {}
        radar = raw.get("radar", {})
        if radar:
            cfg["lookback_hours"] = int(radar.get("lookback_hours", cfg["lookback_hours"]))
            cfg["lab_lookback_days"] = int(radar.get("lab_lookback_days", cfg["lab_lookback_days"]))
            cfg["max_items_per_source"] = int(radar.get("max_items_per_source", cfg["max_items_per_source"]))
            cfg["top_n_output"] = int(radar.get("top_n_output", cfg["top_n_output"]))
            cfg["proxy"] = str(radar.get("proxy", "") or "")
            if radar.get("keywords_high"):
                cfg["keywords_high"] = [str(k).lower() for k in radar["keywords_high"]]
            if radar.get("keywords_exclude"):
                cfg["keywords_exclude"] = [str(k).lower() for k in radar["keywords_exclude"]]
            if radar.get("keywords_downweight"):
                cfg["keywords_downweight"] = [str(k).lower() for k in radar["keywords_downweight"]]
            srcs = radar.get("sources", {})
            if "hacker_news" in srcs:
                cfg["hn_enabled"] = bool(srcs["hacker_news"].get("enabled", True))
                cfg["hn_min_points"] = int(srcs["hacker_news"].get("min_points", 80))
            if "show_hn" in srcs:
                cfg["show_hn_enabled"] = bool(srcs["show_hn"].get("enabled", True))
                cfg["show_hn_min_points"] = int(srcs["show_hn"].get("min_points", 20))
            if "github_trending" in srcs:
                cfg["gh_enabled"] = bool(srcs["github_trending"].get("enabled", True))
                cfg["gh_min_stars"] = int(srcs["github_trending"].get("min_stars", 150))
            if srcs.get("official_labs"):
                cfg["official_labs"] = srcs["official_labs"]
            if srcs.get("titans_drama_feeds"):
                cfg["titans_drama_feeds"] = srcs["titans_drama_feeds"]
            if srcs.get("influencer_feeds"):
                cfg["influencer_feeds"] = srcs["influencer_feeds"]
            if srcs.get("rss_feeds"):
                cfg["rss_feeds"] = srcs["rss_feeds"]
        return cfg
    except Exception:
        pass

    text = CONFIG_PATH.read_text(encoding="utf-8")
    for key, target in [
        ("lookback_hours", "lookback_hours"),
        ("lab_lookback_days", "lab_lookback_days"),
        ("max_items_per_source", "max_items_per_source"),
        ("top_n_output", "top_n_output"),
    ]:
        m = re.search(rf"^\s*{key}:\s*(\d+)", text, re.MULTILINE)
        if m:
            cfg[target] = int(m.group(1))
    m_proxy = re.search(r'^\s*proxy:\s*"([^"]*)"', text, re.MULTILINE)
    if m_proxy and m_proxy.group(1).strip():
        cfg["proxy"] = m_proxy.group(1).strip()
    return cfg


def build_opener(proxy: str = "") -> urllib.request.OpenerDirector:
    handlers: List[Any] = []
    effective_proxy = proxy or os.environ.get("HTTPS_PROXY") or os.environ.get("HTTP_PROXY") or ""
    if effective_proxy:
        handlers.append(urllib.request.ProxyHandler({"http": effective_proxy, "https": effective_proxy}))
    ctx = ssl.create_default_context()
    handlers.append(urllib.request.HTTPSHandler(context=ctx))
    return urllib.request.build_opener(*handlers)


def http_get(opener: urllib.request.OpenerDirector, url: str, timeout: int = 12, extra_headers: Optional[Dict[str, str]] = None) -> bytes:
    headers = {
        "User-Agent": USER_AGENT,
        "Accept": "application/json, application/xml, text/xml, text/html, */*",
    }
    if extra_headers:
        headers.update(extra_headers)
    req = urllib.request.Request(url, headers=headers)
    with opener.open(req, timeout=timeout) as resp:
        return resp.read()


def parse_datetime_any(val: str) -> Optional[dt.datetime]:
    if not val:
        return None
    val = val.strip()
    try:
        parsed = email.utils.parsedate_to_datetime(val)
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=dt.timezone.utc)
        return parsed.astimezone(dt.timezone.utc)
    except Exception:
        pass
    try:
        iso = val.replace("Z", "+00:00")
        parsed = dt.datetime.fromisoformat(iso)
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=dt.timezone.utc)
        return parsed.astimezone(dt.timezone.utc)
    except Exception:
        pass
    m = re.search(r"(\d{4}-\d{2}-\d{2})", val)
    if m:
        try:
            return dt.datetime.strptime(m.group(1), "%Y-%m-%d").replace(tzinfo=dt.timezone.utc)
        except Exception:
            pass
    return None


def fetch_hacker_news(opener: urllib.request.OpenerDirector, cfg: Dict[str, Any], now_utc: dt.datetime) -> Tuple[str, List[Dict[str, Any]], Optional[str]]:
    items: List[Dict[str, Any]] = []
    cutoff_ts = int((now_utc - dt.timedelta(hours=cfg["lookback_hours"])).timestamp())
    min_pts = cfg["hn_min_points"]
    url = (
        f"https://hn.algolia.com/api/v1/search_by_date?"
        f"tags=story&numericFilters=points>{min_pts},created_at_i>{cutoff_ts}&hitsPerPage=60"
    )
    try:
        raw = json.loads(http_get(opener, url).decode("utf-8", errors="replace"))
        for hit in raw.get("hits", []):
            title = (hit.get("title") or "").strip()
            if not title:
                continue
            obj_id = hit.get("objectID", "")
            link = hit.get("url") or f"https://news.ycombinator.com/item?id={obj_id}"
            hn_link = f"https://news.ycombinator.com/item?id={obj_id}"
            pts = int(hit.get("points") or 0)
            comments = int(hit.get("num_comments") or 0)
            created_at = parse_datetime_any(hit.get("created_at") or "")
            items.append({
                "source": "Hacker News",
                "title": title,
                "url": link,
                "discussion_url": hn_link,
                "x_handle": "",
                "snippet": f"HN {pts} points | {comments} comments",
                "engagement": pts + comments * 0.8,
                "engagement_label": f"{pts} pts / {comments} cmts",
                "published_utc": created_at,
                "default_category": "frontier",
                "source_weight": 1.30,
                "is_official_lab": False,
            })
        return ("Hacker News", items, None)
    except Exception as exc:
        return ("Hacker News", [], str(exc))


def fetch_show_hn(opener: urllib.request.OpenerDirector, cfg: Dict[str, Any], now_utc: dt.datetime) -> Tuple[str, List[Dict[str, Any]], Optional[str]]:
    """Fetch indie developer / AI side-project launches from Show HN."""
    items: List[Dict[str, Any]] = []
    cutoff_ts = int((now_utc - dt.timedelta(hours=max(cfg["lookback_hours"], 96))).timestamp())
    min_pts = cfg["show_hn_min_points"]
    url = (
        f"https://hn.algolia.com/api/v1/search_by_date?"
        f"tags=show_hn&numericFilters=points>{min_pts},created_at_i>{cutoff_ts}&hitsPerPage=40"
    )
    try:
        raw = json.loads(http_get(opener, url).decode("utf-8", errors="replace"))
        for hit in raw.get("hits", []):
            title = (hit.get("title") or "").strip()
            if not title:
                continue
            obj_id = hit.get("objectID", "")
            link = hit.get("url") or f"https://news.ycombinator.com/item?id={obj_id}"
            hn_link = f"https://news.ycombinator.com/item?id={obj_id}"
            pts = int(hit.get("points") or 0)
            comments = int(hit.get("num_comments") or 0)
            created_at = parse_datetime_any(hit.get("created_at") or "")
            story_text = strip_html(hit.get("story_text") or "", 220)
            items.append({
                "source": "Show HN (独立产品)",
                "title": title,
                "url": link,
                "discussion_url": hn_link,
                "x_handle": "",
                "snippet": story_text or f"Show HN indie launch: {pts} pts / {comments} cmts",
                "engagement": (pts + comments) * 1.4,
                "engagement_label": f"{pts} pts / {comments} cmts",
                "published_utc": created_at,
                "default_category": "business",
                "source_weight": 1.40,
                "is_official_lab": False,
            })
        return ("Show HN (独立产品)", items, None)
    except Exception as exc:
        return ("Show HN (独立产品)", [], str(exc))


def fetch_github(opener: urllib.request.OpenerDirector, cfg: Dict[str, Any], now_utc: dt.datetime) -> Tuple[str, List[Dict[str, Any]], Optional[str]]:
    items: List[Dict[str, Any]] = []
    since_date = (now_utc - dt.timedelta(days=14)).strftime("%Y-%m-%d")
    min_stars = cfg["gh_min_stars"]
    query = urllib.parse.quote(f"(ai OR llm OR agent OR claude OR openai) created:>{since_date} stars:>={min_stars}")
    url = f"https://api.github.com/search/repositories?q={query}&sort=stars&order=desc&per_page={cfg['max_items_per_source']}"
    try:
        raw = json.loads(
            http_get(opener, url, extra_headers={"Accept": "application/vnd.github+json"}).decode("utf-8", errors="replace")
        )
        for repo in raw.get("items", []):
            full_name = repo.get("full_name", "")
            desc = (repo.get("description") or "").strip()
            stars = int(repo.get("stargazers_count") or 0)
            lang = repo.get("language") or "Unknown"
            created_at = parse_datetime_any(repo.get("created_at") or "")
            items.append({
                "source": "GitHub Breakout",
                "title": f"{full_name}: {desc}" if desc else full_name,
                "url": repo.get("html_url", ""),
                "discussion_url": repo.get("html_url", ""),
                "x_handle": "",
                "snippet": f"Lang: {lang} | {strip_html(desc, 220)}",
                "engagement": stars,
                "engagement_label": f"{stars} stars ({lang})",
                "published_utc": created_at,
                "default_category": "frontier",
                "source_weight": 1.15,
                "is_official_lab": False,
            })
        return ("GitHub Breakout", items, None)
    except Exception as exc:
        return ("GitHub Breakout", [], str(exc))


def fetch_deepseek_html(opener: urllib.request.OpenerDirector, feed: Dict[str, Any], cfg: Dict[str, Any], now_utc: dt.datetime) -> Tuple[str, List[Dict[str, Any]], Optional[str]]:
    name = str(feed.get("name", "DeepSeek 官方更新"))
    url = str(feed.get("url", "https://api-docs.deepseek.com/updates/"))
    x_handle = str(feed.get("x_handle", "deepseek_ai"))
    weight = float(feed.get("weight", 1.55))
    cutoff = now_utc - dt.timedelta(days=cfg["lab_lookback_days"])
    try:
        raw_html = http_get(opener, url, timeout=12).decode("utf-8", errors="replace")
        body_match = re.search(r"<body[^>]*>(.*)</body>", raw_html, re.S | re.I)
        body_html = body_match.group(1) if body_match else raw_html
        body_text = strip_html(body_html, 12000)
        matches = list(re.finditer(r"Date:\s*(\d{4}-\d{2}-\d{2})", body_text))
        items: List[Dict[str, Any]] = []
        for idx, m in enumerate(matches[:4]):
            date_str = m.group(1)
            pub_dt = parse_datetime_any(date_str)
            if pub_dt and pub_dt < cutoff:
                continue
            start = m.end()
            end = matches[idx + 1].start() if idx + 1 < len(matches) else start + 260
            chunk = body_text[start:end].strip()[:260]
            title_head = re.split(r"[。.!?]", chunk)[0][:90].strip() if chunk else f"DeepSeek API Update ({date_str})"
            items.append({
                "source": name,
                "title": f"DeepSeek 更新 ({date_str}): {title_head}",
                "url": url,
                "discussion_url": f"https://x.com/{x_handle}",
                "x_handle": x_handle,
                "snippet": chunk,
                "engagement": 260.0,
                "engagement_label": f"@{x_handle} 官方发布",
                "published_utc": pub_dt,
                "default_category": "official_lab",
                "source_weight": weight,
                "is_official_lab": True,
            })
        return (name, items, None)
    except Exception as exc:
        return (name, [], str(exc))


def _local_tag(tag: str) -> str:
    return tag.split("}", 1)[-1].lower() if "}" in tag else tag.lower()


def parse_feed_xml(
    xml_bytes: bytes,
    feed_name: str,
    category: str,
    weight: float,
    x_handle: str,
    now_utc: dt.datetime,
    window_hours: int,
    is_influencer_short: bool = False,
    is_official_lab: bool = False,
) -> List[Dict[str, Any]]:
    items: List[Dict[str, Any]] = []
    root = ET.fromstring(xml_bytes)
    cutoff = now_utc - dt.timedelta(hours=window_hours)

    entries: List[ET.Element] = []
    for elem in root.iter():
        lt = _local_tag(elem.tag)
        if lt in ("item", "entry"):
            entries.append(elem)

    for entry in entries:
        title = ""
        link = ""
        summary = ""
        pub_str = ""
        for child in entry:
            lt = _local_tag(child.tag)
            if lt == "title" and not title:
                title = (child.text or "").strip()
            elif lt == "link" and not link:
                href = child.attrib.get("href")
                rel = child.attrib.get("rel", "alternate")
                if href and rel in ("alternate", ""):
                    link = href.strip()
                elif child.text and child.text.strip():
                    link = child.text.strip()
            elif lt in ("description", "summary", "content") and not summary:
                summary = strip_html(child.text or "", 300)
            elif lt in ("pubdate", "published", "updated", "date") and not pub_str:
                pub_str = (child.text or "").strip()

        if not title and summary:
            if len(summary) < 45:
                continue
            title = summary[:115].rstrip() + ("..." if len(summary) > 115 else "")

        if not title or not link:
            continue
        pub_dt = parse_datetime_any(pub_str)
        if pub_dt and pub_dt < cutoff:
            continue

        eng_base = 250.0 if is_official_lab else (220.0 if is_influencer_short else 135.0)
        if is_official_lab:
            label = f"@{x_handle} 官方发布" if x_handle else "大厂官方"
        elif is_influencer_short:
            label = f"@{x_handle} 一手动态" if x_handle else "博主一手"
        else:
            label = "专栏/商业 RSS"

        items.append({
            "source": feed_name,
            "title": html.unescape(title),
            "url": link,
            "discussion_url": f"https://x.com/{x_handle}" if x_handle else link,
            "x_handle": x_handle,
            "snippet": summary,
            "engagement": eng_base,
            "engagement_label": label,
            "published_utc": pub_dt,
            "default_category": category,
            "source_weight": weight,
            "is_official_lab": is_official_lab,
        })
    return items


def fetch_rss_feed(
    opener: urllib.request.OpenerDirector,
    feed: Dict[str, Any],
    cfg: Dict[str, Any],
    now_utc: dt.datetime,
    mode: str = "rss",
) -> Tuple[str, List[Dict[str, Any]], Optional[str]]:
    if feed.get("type") == "deepseek_html":
        return fetch_deepseek_html(opener, feed, cfg, now_utc)

    name = str(feed.get("name", "RSS"))
    url = str(feed.get("url", ""))
    x_handle = str(feed.get("x_handle", "") or "")
    weight = float(feed.get("weight", 1.2))
    is_lab = mode == "lab"
    is_inf = mode == "influencer"
    is_titan = mode == "titan"
    cat = "official_lab" if is_lab else ("titan_drama" if is_titan else str(feed.get("category", "frontier")))
    window_hours = cfg["lab_lookback_days"] * 24 if is_lab else (cfg["lookback_hours"] if (is_inf or is_titan) else max(cfg["lookback_hours"], 120))

    try:
        xml_bytes = http_get(opener, url, timeout=14)
        parsed = parse_feed_xml(
            xml_bytes, name, cat, weight, x_handle, now_utc, window_hours,
            is_influencer_short=is_inf, is_official_lab=is_lab,
        )
        if is_titan:
            for item in parsed:
                item["engagement"] = 230.0
                item["engagement_label"] = f"@{x_handle} 巨头/大瓜" if x_handle else "突发争议"
        limit = 8 if is_titan else cfg["max_items_per_source"]
        return (name, parsed[:limit], None)
    except Exception as exc:
        return (name, [], str(exc))


def classify_and_score(item: Dict[str, Any], cfg: Dict[str, Any], now_utc: dt.datetime) -> Tuple[bool, float, str, List[str]]:
    blob = f"{item['title']} {item['snippet']} {item['url']}".lower()

    # Hard exclusions (workplace, free-API spam, B2B customer stories, ultra-obscure binary/kernel repos)
    for bad in cfg["keywords_exclude"]:
        if bad and bad in blob:
            return (False, 0.0, "", [])

    matched_kw: List[str] = []
    for kw in cfg["keywords_high"]:
        if not kw:
            continue
        if len(kw) <= 3:
            if re.search(rf"\b{re.escape(kw)}\b", blob):
                matched_kw.append(kw)
        else:
            if kw in blob:
                matched_kw.append(kw)

    # Broad sources require at least 1 relevant keyword hit
    broad_sources = ("Hacker News", "Show HN (独立产品)", "Product Hunt")
    if item["source"] in broad_sources and not matched_kw:
        return (False, 0.0, "", [])

    # Down-weight obscure low-level geek / hardware / dry compliance topics
    downweight_hits = 0
    for dw in cfg.get("keywords_downweight", []):
        if dw and dw in blob:
            downweight_hits += 1

    cat = item.get("default_category", "frontier")
    if cat not in ("official_lab", "influencer", "titan_drama"):
        if any(h in blob for h in BUSINESS_HINTS):
            cat = "business"
        elif any(h in blob for h in TREND_HINTS):
            cat = "trend"

    eng_score = math.log1p(max(0.0, float(item.get("engagement") or 0.0))) * 4.5
    kw_score = min(len(matched_kw), 5) * 3.2

    recency_score = 4.0
    pub_dt = item.get("published_utc")
    if isinstance(pub_dt, dt.datetime):
        age_hours = max(0.0, (now_utc - pub_dt).total_seconds() / 3600.0)
        if age_hours <= 18:
            recency_score = 10.0
        elif age_hours <= 48:
            recency_score = 7.0
        elif age_hours <= 96:
            recency_score = 4.0
        else:
            recency_score = 1.0

    penalty = min(downweight_hits * 18.0, 36.0)
    total = (eng_score + kw_score + recency_score) * float(item.get("source_weight", 1.0)) - penalty
    return (True, round(total, 2), cat, matched_kw[:5])


def normalize_dedup_key(url: str, title: str) -> Tuple[str, str]:
    parsed = urllib.parse.urlparse(url.lower().strip())
    clean_url = f"{parsed.netloc}{parsed.path}".rstrip("/")
    clean_title = re.sub(r"[^a-z0-9]+", "", title.lower())[:60]
    return (clean_url, clean_title)


def category_cn(cat: str) -> str:
    return {
        "official_lab": "大厂官方一手",
        "titan_drama": "大佬交锋/大瓜",
        "influencer": "博主一手 (可引用)",
        "business": "商业/变现 (15%)",
        "trend": "趋势/锐评 (15%)",
        "frontier": "前沿/工具 (70%)",
    }.get(cat, "前沿/工具 (70%)")


def render_markdown(
    lab_digest: List[Dict[str, Any]],
    items: List[Dict[str, Any]],
    health: List[Tuple[str, int, Optional[str]]],
    now_local: dt.datetime,
    cfg: Dict[str, Any],
) -> str:
    lines: List[str] = []
    date_str = now_local.strftime("%Y-%m-%d %H:%M")
    lines.append(f"# 英文区 AI 大厂一手 + 顶流博主 + 商业变现雷达 ({date_str})")
    lines.append("")
    lines.append(f"- 常规抓取窗口：`{cfg['lookback_hours']}` 小时 | 大厂官方追踪窗口：`{cfg['lab_lookback_days']}` 天")
    lines.append(f"- 已自动过滤：免费 API / Awesome 导航 / B2B 软文 / 职场吐槽，并对底层硬件/学术冷门词降权")
    lines.append("")

    # Section 1: Big AI Labs Official Releases Dashboard
    lines.append("## 一、几大 AI 厂商一手最新动态（OpenAI / Claude / Google / Grok / NVIDIA / Meta / Cursor / DeepSeek）")
    lines.append("")
    if lab_digest:
        lines.append("| 厂商 | 发布时间 (北京) | 官方标题 | 原文 / X 官方号 |")
        lines.append("| :--- | :---: | :--- | :--- |")
        for it in lab_digest:
            safe_title = it["title"].replace("|", "\\|")
            x_link = f" · [@{it['x_handle']}](https://x.com/{it['x_handle']})" if it.get("x_handle") else ""
            lines.append(f"| **{it['source']}** | {it.get('published_bj') or '近期'} | {safe_title} | [原文]({it['url']}){x_link} |")
    else:
        lines.append("- 最近窗口内暂无大厂新公告。")
    lines.append("")

    # Section 2: One-Click Live X Quote Radar
    lines.append("## 二、一键直达：英文区顶流大 V 实时引用搜索（10 秒挑最火原推 Quote）")
    lines.append("")
    lines.append("- **硅谷巨头 & 顶流大佬实时流（马斯克/英伟达/杨立昆/Sama/Karpathy，min_faves≥500）**：[点此直达 X 巨头实时流](https://x.com/search?q=(from%3Aelonmusk%20OR%20from%3Anvidia%20OR%20from%3Aylecun%20OR%20from%3Asama%20OR%20from%3Akarpathy%20OR%20from%3ADarioAmodei%20OR%20from%3Ademishassabis)%20min_faves%3A500&f=live)")
    lines.append("- **六大厂商官方实时流（min_faves≥500）**：[点此直达 X 官方发布流](https://x.com/search?q=(from%3AOpenAI%20OR%20from%3AAnthropicAI%20OR%20from%3Aclaudeai%20OR%20from%3AGoogleDeepMind%20OR%20from%3Axai%20OR%20from%3Agrok%20OR%20from%3Anvidia%20OR%20from%3Adeepseek_ai%20OR%20from%3Acursor_ai)%20min_faves%3A500&f=live)")
    lines.append("- **英文顶流个人观点池（min_faves≥300）**：[点此直达 X 顶流观点流](https://x.com/search?q=(from%3Aemollick%20OR%20from%3Alevelsio%20OR%20from%3Aswyx%20OR%20from%3Arauchg%20OR%20from%3Agregisenberg%20OR%20from%3Arowancheung%20OR%20from%3Aalexalbert__%20OR%20from%3Anatolambert)%20min_faves%3A300&f=live)")
    lines.append("- **海外独立开发 & AI 搞钱案例（min_faves≥200）**：[点此直达 AI 商业变现流](https://x.com/search?q=(from%3Alevelsio%20OR%20from%3Agregisenberg%20OR%20from%3Amarc_louvion%20OR%20from%3Adanny_postmaa%20OR%20from%3Aamasad)%20min_faves%3A200&f=live)")
    lines.append("")

    ok_sources = [f"{name}({cnt})" for name, cnt, err in health if not err]
    err_sources = [f"{name}: {err}" for name, _, err in health if err]
    lines.append("## 三、情报源健康度")
    lines.append(f"- 成功（{len(ok_sources)}/{len(health)}）：" + (", ".join(ok_sources) if ok_sources else "无"))
    if err_sources:
        lines.append(f"- 超时/跳过（{len(err_sources)}）：" + " | ".join(err_sources))
    lines.append("")

    lines.append("## 四、去噪后高传播候选池（Top 25，供 `x-radar` 精筛成 Top 12–15）")
    lines.append("")
    lines.append("| # | 评分 | 发布时间 (北京) | 板块 | 来源 | 热度/标签 | 英文标题 / 一手原话 |")
    lines.append("| :-: | :-: | :---: | :--- | :--- | :--- | :--- |")
    for idx, it in enumerate(items, 1):
        safe_title = it["title"].replace("|", "\\|")
        bj_time = it.get("published_bj") or "近期"
        lines.append(
            f"| {idx} | {it['radar_score']} | {bj_time} | {category_cn(it['category'])} | {it['source']} | {it['engagement_label']} | [{safe_title}]({it['url']}) |"
        )
    lines.append("")

    lines.append("## 五、详细素材卡片")
    lines.append("")
    for idx, it in enumerate(items, 1):
        pub = it["published_iso"] or "N/A"
        kws = ", ".join(it.get("matched_keywords", [])) or "-"
        lines.append(f"### {idx}. {it['title']}")
        lines.append(f"- **板块**：{category_cn(it['category'])} | **来源**：{it['source']} | **评分**：`{it['radar_score']}` | **标签**：{it['engagement_label']}")
        lines.append(f"- **发布时间 (UTC)**：{pub} | **命中关键词**：`{kws}`")
        lines.append(f"- **原文链接**：{it['url']}")
        if it.get("x_handle"):
            lines.append(f"- **去 X 找原推引用**：https://x.com/{it['x_handle']}")
        elif it.get("discussion_url") and it["discussion_url"] != it["url"]:
            lines.append(f"- **讨论区**：{it['discussion_url']}")
        if it.get("snippet"):
            lines.append(f"- **摘要/原话**：{it['snippet']}")
        lines.append("")

    return "\n".join(lines)


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    cfg = load_config()

    parser = argparse.ArgumentParser(description="Fetch Big-Lab releases, English influencers, and indie AI business signals.")
    parser.add_argument("--hours", type=int, default=cfg["lookback_hours"], help="Lookback window in hours")
    parser.add_argument("--top", type=int, default=cfg["top_n_output"], help="Top N items to keep")
    parser.add_argument("--proxy", type=str, default=cfg["proxy"], help="Optional HTTP/HTTPS proxy URL")
    parser.add_argument("--no-save", action="store_true", help="Print summary without saving files")
    args = parser.parse_args()

    cfg["lookback_hours"] = args.hours
    cfg["top_n_output"] = args.top
    opener = build_opener(args.proxy)
    now_utc = dt.datetime.now(dt.timezone.utc)
    now_local = dt.datetime.now()

    with concurrent.futures.ThreadPoolExecutor(max_workers=14) as pool:
        futures: List[concurrent.futures.Future] = []
        for lab in cfg.get("official_labs", []):
            futures.append(pool.submit(fetch_rss_feed, opener, lab, cfg, now_utc, "lab"))
        for td in cfg.get("titans_drama_feeds", []):
            futures.append(pool.submit(fetch_rss_feed, opener, td, cfg, now_utc, "titan"))
        for inf in cfg.get("influencer_feeds", []):
            futures.append(pool.submit(fetch_rss_feed, opener, inf, cfg, now_utc, "influencer"))
        for feed in cfg.get("rss_feeds", []):
            futures.append(pool.submit(fetch_rss_feed, opener, feed, cfg, now_utc, "rss"))
        if cfg["hn_enabled"]:
            futures.append(pool.submit(fetch_hacker_news, opener, cfg, now_utc))
        if cfg["show_hn_enabled"]:
            futures.append(pool.submit(fetch_show_hn, opener, cfg, now_utc))
        if cfg["gh_enabled"]:
            futures.append(pool.submit(fetch_github, opener, cfg, now_utc))

        raw_items: List[Dict[str, Any]] = []
        health: List[Tuple[str, int, Optional[str]]] = []
        for fut in concurrent.futures.as_completed(futures):
            name, got, err = fut.result()
            health.append((name, len(got), err))
            raw_items.extend(got)

    scored: List[Dict[str, Any]] = []
    seen_urls = set()
    seen_titles = set()

    for it in raw_items:
        keep, score, cat, kws = classify_and_score(it, cfg, now_utc)
        if not keep:
            continue
        url_key, title_key = normalize_dedup_key(it["url"], it["title"])
        if url_key in seen_urls or (title_key and title_key in seen_titles):
            continue
        seen_urls.add(url_key)
        if title_key:
            seen_titles.add(title_key)

        pub_dt = it.get("published_utc")
        bj_tz = dt.timezone(dt.timedelta(hours=8))
        it_out = dict(it)
        it_out["radar_score"] = score
        it_out["category"] = cat
        it_out["matched_keywords"] = kws
        it_out["published_iso"] = pub_dt.strftime("%Y-%m-%d %H:%M") if isinstance(pub_dt, dt.datetime) else ""
        it_out["published_bj"] = pub_dt.astimezone(bj_tz).strftime("%m-%d %H:%M") if isinstance(pub_dt, dt.datetime) else ""
        it_out["published_ts"] = pub_dt.timestamp() if isinstance(pub_dt, dt.datetime) else 0.0
        it_out.pop("published_utc", None)
        scored.append(it_out)

    # Build dedicated Big-Lab official digest (up to 2 newest non-downweighted releases per lab)
    lab_all = [x for x in scored if x.get("is_official_lab")]
    lab_all.sort(key=lambda x: (x["published_ts"], x["radar_score"]), reverse=True)
    lab_digest: List[Dict[str, Any]] = []
    lab_counts: Dict[str, int] = {}
    for x in lab_all:
        src = x["source"]
        if lab_counts.get(src, 0) < 2:
            lab_digest.append(x)
            lab_counts[src] = lab_counts.get(src, 0) + 1

    # Build balanced Top N pool
    scored.sort(key=lambda x: x["radar_score"], reverse=True)
    top_n = cfg["top_n_output"]
    selected: List[Dict[str, Any]] = []
    selected_ids = set()
    source_counts: Dict[str, int] = {}

    def try_add(item: Dict[str, Any], max_per_source: int = 4) -> bool:
        iid = id(item)
        if iid in selected_ids:
            return False
        src = item["source"]
        cap = 3 if src == "GitHub Breakout" else max_per_source
        if source_counts.get(src, 0) >= cap:
            return False
        selected.append(item)
        selected_ids.add(iid)
        source_counts[src] = source_counts.get(src, 0) + 1
        return True

    # Guaranteed quotas: Big-Lab (4) + Titans/Drama (5) + Influencers (4) + Business/Indie (5) + Trend (3)
    for cat_needed, min_cnt, cap in [
        ("titan_drama", 5, 2),
        ("official_lab", 4, 2),
        ("influencer", 4, 3),
        ("business", 5, 3),
        ("trend", 3, 3),
    ]:
        added = 0
        for it in scored:
            if it["category"] == cat_needed and try_add(it, max_per_source=cap):
                added += 1
                if added >= min_cnt:
                    break

    for it in scored:
        if len(selected) >= top_n:
            break
        try_add(it, max_per_source=4)

    selected.sort(key=lambda x: x["radar_score"], reverse=True)
    top_items = selected[:top_n]

    md_output = render_markdown(lab_digest, top_items, health, now_local, cfg)

    if not args.no_save:
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        day_tag = now_local.strftime("%Y-%m-%d")
        md_path = OUTPUT_DIR / f"{day_tag}-radar.md"
        json_path = OUTPUT_DIR / f"{day_tag}-radar.json"
        md_path.write_text(md_output, encoding="utf-8")
        json_path.write_text(
            json.dumps({"official_labs": lab_digest, "top_items": top_items}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        print(f"[OK] Saved {len(lab_digest)} official lab updates + {len(top_items)} ranked signals to:")
        print(f"  - {md_path}")
        print(f"  - {json_path}")
    else:
        print(md_output)

    ok_cnt = sum(1 for _, _, err in health if not err)
    print(f"[SUMMARY] Sources OK: {ok_cnt}/{len(health)} | Raw fetched: {len(raw_items)} | Labs: {len(lab_digest)} | Ranked kept: {len(top_items)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
