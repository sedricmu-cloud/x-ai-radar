#!/usr/bin/env python3
"""
Chinese X Anti-AI-Slop Linter (deai_check.py).

Mechanically scans tweet blocks in a Markdown file (or --text) for telltale
Chinese AI-generated patterns:
- Symmetrical aphorisms ("不是A而是B", "从来不在A而在B", "比...更值钱")
- Marketing/WeChat openers ("建议先点书签", "值得看一眼", "提了个醒", "很多人以为")
- Robotic essay transitions ("原因很简单", "直接后果", "值得一提的是", "本质上")
- Overused bullet/emoji burger templates

Usage:
  python scripts/deai_check.py drafts/example.md
  python scripts/deai_check.py --text "你的推文"
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import List, Tuple

from x_len import extract_tweet_blocks

RULES: List[Tuple[str, re.Pattern]] = [
    ("对称金句「不是A而是B」", re.compile(r"(?:不是|不再是)[^，。\n]{1,18}[，,]?\s*而是")),
    ("对称金句「不在A而在B」", re.compile(r"(?:从来)?不在[^，。\n]{1,14}[，,]?\s*而在")),
    ("对称对比「一边是…另一边是…」", re.compile(r"一边是.{1,30}另一边是", re.DOTALL)),
    ("结尾升华腔「…比…更值钱/重要」", re.compile(r"(?:正在)?比[^，。\n]{1,12}更(?:值钱|重要|稀缺)")),
    ("营销号起手式「建议先点书签/收藏」", re.compile(r"建议(?:先)?(?:点)?(?:书签|收藏)")),
    ("营销号起手式「值得看一眼/提了个醒」", re.compile(r"(?:值得看一眼|提了个醒|放一起看很讽刺)")),
    ("营销号起手式「很多人以为」", re.compile(r"(?:很多人|大多数人|所有人)(?:都)?(?:以为|在夸)")),
    ("书面过渡词（AI论文腔）", re.compile(r"(?:原因很(?:简单|现实)|直接后果|值得一提的是|不可否认|总而言之|综上所述|换句话说|本质上(?:是|在于)|核心在于|显而易见|与此同时)")),
    ("宏大空词/震惊体", re.compile(r"(?:赋能|抓手|范式转移|颠覆性|革命性|史诗级|核弹级|王炸|彻底变天|日新月异|时代红利|护城河)")),
    ("廉价引流话术", re.compile(r"(?:让我们一起来看看|话不多说|家人们|谁懂啊|快去试试|冲就完了)")),
    ("爹味说教腔", re.compile(r"(?:你必须意识到|千万别再|每个人都应该|给你提个醒)")),
    ("浅层吃瓜播报腔", re.compile(r"(?:炸了个大瓜|捅了马蜂窝|把(?:一手)?好牌打烂|捏把汗|点炸了)")),
]


def inspect_text(text: str) -> List[str]:
    hits: List[str] = []
    for name, pat in RULES:
        m = pat.search(text)
        if m:
            snippet = m.group(0).replace("\n", " ")
            hits.append(f"{name} -> 「{snippet}」")

    # Check overly neat bullet list + 👇 combo
    bullet_lines = sum(1 for ln in text.splitlines() if ln.strip().startswith(("•", "- ", "1.", "2.", "3.")))
    if bullet_lines >= 3 and "👇" in text:
        hits.append("工整营销号汉堡包结构（3行以上列表 + 👇结尾）")

    # Check excessive emojis (>2)
    emoji_count = len(re.findall(r"[\U0001F300-\U0001FAFF\u2600-\u27BF]", text))
    if emoji_count > 2:
        hits.append(f"Emoji 过多（{emoji_count} 个，真人短推建议 0–1 个）")

    return hits


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(description="Check tweets for Chinese AI-slop tells.")
    parser.add_argument("file", nargs="?", help="Markdown file with ```text blocks")
    parser.add_argument("--text", help="Direct text to inspect")
    args = parser.parse_args()

    if args.text is not None:
        hits = inspect_text(args.text)
        if hits:
            print("[SMELL] AI味命中：")
            for h in hits:
                print(f"  - {h}")
            return 1
        print("[CLEAN] 0 AI味命中")
        return 0

    if not args.file:
        print("Usage: python scripts/deai_check.py <markdown_file>")
        return 2

    path = Path(args.file)
    if not path.exists():
        print(f"[ERROR] File not found: {path}")
        return 2

    blocks = extract_tweet_blocks(path.read_text(encoding="utf-8"))
    if not blocks:
        print(f"[WARN] No tweet blocks found in {path}")
        return 0

    dirty = 0
    print(f"AI-Smell Scan on {len(blocks)} block(s) in {path}:\n")
    for label, content in blocks:
        hits = inspect_text(content)
        if hits:
            dirty += 1
            print(f"  [SMELL] {label}")
            for h in hits:
                print(f"          - {h}")
        else:
            print(f"  [CLEAN] {label}")

    print(f"\nSummary: {len(blocks) - dirty} CLEAN, {dirty} SMELL")
    return 1 if dirty > 0 else 0


if __name__ == "__main__":
    raise SystemExit(main())
