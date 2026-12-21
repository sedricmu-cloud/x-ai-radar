#!/usr/bin/env python3
"""
X (Twitter) Length & Premium Tier Validator (x_len.py).

Automatically reads `has_premium` from config.yaml (or accepts --free / --premium):
- Free mode (`has_premium: false`): Enforces hard 280 weighted-char limit (safe <= 268).
- Premium mode (`has_premium: true`): Classifies each post into X Premium tiers
  (SHORT <= 280w | MID-DEEP 281-1150w | LONG-POST > 1150w), checks whether the
  first 3 lines (above the mobile "Show more" fold) stay crisp and punchy, and
  enforces only the 25,000-char Premium cap.

Usage:
  python scripts/x_len.py drafts/example.md
  python scripts/x_len.py --free drafts/thread.md
  python scripts/x_len.py --text "你的推文内容"
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import List, Tuple

ROOT_DIR = Path(__file__).resolve().parent.parent
CONFIG_PATH = ROOT_DIR / "config.yaml"

URL_RE = re.compile(r"https?://\S+", re.IGNORECASE)
FENCE_START_RE = re.compile(r"^```(?:text|tweet|x)?\s*$", re.IGNORECASE)
FENCE_END_RE = re.compile(r"^```\s*$")
HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*$")


def read_has_premium_from_config() -> bool:
    target = CONFIG_PATH if CONFIG_PATH.exists() else (ROOT_DIR / "config.example.yaml")
    if not target.exists():
        return False
    text = target.read_text(encoding="utf-8")
    m = re.search(r"^\s*has_premium:\s*(true|false)\b", text, re.MULTILINE | re.IGNORECASE)
    if m:
        return m.group(1).lower() == "true"
    return False


def char_weight(ch: str) -> int:
    code = ord(ch)
    if (
        0x0000 <= code <= 0x10FF
        or 0x2000 <= code <= 0x200D
        or 0x2010 <= code <= 0x201F
        or 0x2032 <= code <= 0x2037
    ):
        return 1
    return 2


def weighted_length(text: str) -> int:
    cleaned = text.strip()
    if not cleaned:
        return 0
    total = 0
    last_end = 0
    for match in URL_RE.finditer(cleaned):
        segment = cleaned[last_end : match.start()]
        total += sum(char_weight(ch) for ch in segment)
        total += 23
        last_end = match.end()
    tail = cleaned[last_end:]
    total += sum(char_weight(ch) for ch in tail)
    return total


def extract_tweet_blocks(md_text: str) -> List[Tuple[str, str]]:
    """Extract fenced ```text / ```tweet blocks along with their nearest heading."""
    blocks: List[Tuple[str, str]] = []
    lines = md_text.splitlines()
    current_heading = "Untitled"
    in_block = False
    buf: List[str] = []
    block_idx = 0

    for line in lines:
        if not in_block:
            h = HEADING_RE.match(line)
            if h:
                current_heading = h.group(2).strip()
                continue
            if FENCE_START_RE.match(line):
                in_block = True
                buf = []
                continue
        else:
            if FENCE_END_RE.match(line):
                in_block = False
                block_idx += 1
                content = "\n".join(buf).strip()
                if content:
                    label = f"#{block_idx} {current_heading}"
                    blocks.append((label, content))
                buf = []
            else:
                buf.append(line)

    return blocks


def status_tag_free(length: int, safe_limit: int, hard_limit: int) -> str:
    if length <= safe_limit:
        return "PASS"
    if length <= hard_limit:
        return "WARN"
    return "FAIL"


def premium_tier(wlen: int, raw_chars: int) -> str:
    if wlen > 25000:
        return "FAIL"
    if wlen <= 280:
        return "SHORT"
    if raw_chars <= 600:
        return "MID-DEEP"
    return "LONG"


def fold_hook_note(content: str) -> str:
    non_empty = [ln.strip() for ln in content.splitlines() if ln.strip()]
    first_para = non_empty[0] if non_empty else ""
    if len(first_para) > 65:
        return " [提示: 首段偏长，建议拆短提升前3行钩子]"
    return ""


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    default_premium = read_has_premium_from_config()

    parser = argparse.ArgumentParser(description="Validate X post lengths (auto-detects Free vs Premium).")
    parser.add_argument("file", nargs="?", help="Markdown file containing ```text tweet blocks")
    parser.add_argument("--text", help="Direct tweet text to check")
    parser.add_argument("--free", action="store_true", help="Force Free-account 280 weighted-char enforcement")
    parser.add_argument("--premium", action="store_true", help="Force X Premium tier mode")
    parser.add_argument("--safe", type=int, default=268, help="Safe weighted char limit in Free mode (default: 268)")
    parser.add_argument("--limit", type=int, default=280, help="Hard weighted char limit in Free mode (default: 280)")
    args = parser.parse_args()

    is_premium = True if args.premium else (False if args.free else default_premium)

    if args.text is not None:
        raw = args.text.strip()
        wlen = weighted_length(raw)
        if is_premium:
            tier = premium_tier(wlen, len(raw))
            print(f"[{tier}] {len(raw)} chars ({wlen}w) | Premium Mode{fold_hook_note(raw)}")
            return 1 if tier == "FAIL" else 0
        tag = status_tag_free(wlen, args.safe, args.limit)
        print(f"[{tag}] {wlen}/{args.limit} weighted chars (raw chars: {len(raw)})")
        return 1 if tag == "FAIL" else 0

    if not args.file:
        raw = sys.stdin.read().strip()
        wlen = weighted_length(raw)
        if is_premium:
            tier = premium_tier(wlen, len(raw))
            print(f"[{tier}] {len(raw)} chars ({wlen}w)")
            return 1 if tier == "FAIL" else 0
        tag = status_tag_free(wlen, args.safe, args.limit)
        print(f"[{tag}] {wlen}/{args.limit} weighted chars")
        return 1 if tag == "FAIL" else 0

    path = Path(args.file)
    if not path.exists():
        print(f"[ERROR] File not found: {path}")
        return 2

    md_text = path.read_text(encoding="utf-8")
    blocks = extract_tweet_blocks(md_text)
    if not blocks:
        print(f"[WARN] No ```text / ```tweet blocks found in {path}")
        return 0

    if is_premium:
        print(f"Checking {len(blocks)} block(s) in {path} [X Premium 蓝V模式]:\n")
        failed = 0
        counts = {"SHORT": 0, "MID-DEEP": 0, "LONG": 0}
        for label, content in blocks:
            wlen = weighted_length(content)
            rlen = len(content)
            tier = premium_tier(wlen, rlen)
            if tier == "FAIL":
                failed += 1
            else:
                counts[tier] += 1
            preview = content.splitlines()[0][:28]
            note = fold_hook_note(content) if tier != "SHORT" else ""
            print(f"  [{tier:8s}] {rlen:4d}字 ({wlen:4d}w) | {label} | {preview}...{note}")
        print(f"\nSummary: {counts['SHORT']} SHORT, {counts['MID-DEEP']} MID-DEEP, {counts['LONG']} LONG, {failed} FAIL")
        return 1 if failed > 0 else 0

    failed = 0
    warned = 0
    print(f"Checking {len(blocks)} tweet block(s) in {path} [Free Mode: safe <= {args.safe}, hard <= {args.limit}]:\n")
    for label, content in blocks:
        wlen = weighted_length(content)
        tag = status_tag_free(wlen, args.safe, args.limit)
        if tag == "FAIL":
            failed += 1
        elif tag == "WARN":
            warned += 1
        preview = content.splitlines()[0][:32]
        print(f"  [{tag:4s}] {wlen:3d}/{args.limit} | {label} | {preview}...")

    print(f"\nSummary: {len(blocks) - failed - warned} PASS, {warned} WARN, {failed} FAIL")
    return 1 if failed > 0 else 0


if __name__ == "__main__":
    raise SystemExit(main())
