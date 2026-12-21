#!/usr/bin/env python3
"""
X Premium Analytics CSV Analyzer (csv_review.py).

Parses X Premium exported content CSV files (supports both English and Chinese
X Analytics column names) and outputs a structured performance diagnosis report:
- Overall KPIs (total impressions, avg bookmark rate, engagement rate, follows)
- Performance breakdown by length band (SHORT / MID-DEEP / LONG)
- Top 5 highest-impression, Top 5 highest-bookmark-rate, and Bottom 5 posts

Usage:
  python scripts/csv_review.py analytics/account_analytics_content_*.csv
  python scripts/csv_review.py            # auto-picks the newest .csv in analytics/
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import sys
from pathlib import Path
from typing import Dict, List, Optional

ROOT_DIR = Path(__file__).resolve().parent.parent
ANALYTICS_DIR = ROOT_DIR / "analytics"

COLUMN_ALIASES: Dict[str, List[str]] = {
    "date": ["Date", "日期", "Time", "时间"],
    "text": ["Post text", "Tweet text", "帖子文本", "推文文本", "Text", "内容"],
    "link": ["Post Link", "Tweet permalink", "帖子链接", "Link"],
    "impressions": ["Impressions", "展示次数", "浏览量", "Views"],
    "likes": ["Likes", "喜欢", "点赞"],
    "engagements": ["Engagements", "互动次数", "互动"],
    "bookmarks": ["Bookmarks", "书签"],
    "shares": ["Shares", "分享"],
    "new_follows": ["New follows", "新关注者", "涨粉"],
    "replies": ["Replies", "回复"],
    "reposts": ["Reposts", "Retweets", "转帖", "转发"],
    "profile_visits": ["Profile visits", "主页访问量", "个人资料访问"],
    "detail_expands": ["Detail expands", "详情展开"],
}


def map_columns(fieldnames: List[str]) -> Dict[str, str]:
    mapped: Dict[str, str] = {}
    lower_map = {f.strip().lower(): f for f in fieldnames if f}
    for key, aliases in COLUMN_ALIASES.items():
        for a in aliases:
            if a.lower() in lower_map:
                mapped[key] = lower_map[a.lower()]
                break
    return mapped


def to_int(val: Optional[str]) -> int:
    if not val:
        return 0
    cleaned = str(val).replace(",", "").strip()
    try:
        return int(float(cleaned))
    except ValueError:
        return 0


def length_band(text: str) -> str:
    n = len(text.strip())
    if n <= 160:
        return "短推 (≤160字)"
    if n <= 600:
        return "中长深拆贴 (161-600字)"
    return "长贴/长文 (>600字)"


def find_latest_csv() -> Optional[Path]:
    if not ANALYTICS_DIR.exists():
        return None
    csvs = sorted(ANALYTICS_DIR.glob("*.csv"), key=lambda p: p.stat().st_mtime, reverse=True)
    return csvs[0] if csvs else None


def analyze_csv(csv_path: Path) -> str:
    rows: List[Dict[str, object]] = []
    with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if not reader.fieldnames:
            raise ValueError("CSV file has no header row.")
        cmap = map_columns(list(reader.fieldnames))
        if "impressions" not in cmap or "text" not in cmap:
            raise ValueError(f"Missing required columns (Impressions/Post text). Found: {reader.fieldnames}")

        for r in reader:
            text = (r.get(cmap["text"]) or "").strip()
            if not text:
                continue
            imp = to_int(r.get(cmap["impressions"]))
            likes = to_int(r.get(cmap.get("likes", "")))
            bmk = to_int(r.get(cmap.get("bookmarks", "")))
            rep = to_int(r.get(cmap.get("replies", "")))
            rt = to_int(r.get(cmap.get("reposts", "")))
            eng = to_int(r.get(cmap.get("engagements", ""))) or (likes + bmk + rep + rt)
            follows = to_int(r.get(cmap.get("new_follows", "")))
            visits = to_int(r.get(cmap.get("profile_visits", "")))
            expands = to_int(r.get(cmap.get("detail_expands", "")))
            date_s = (r.get(cmap.get("date", "")) or "").strip()
            link_s = (r.get(cmap.get("link", "")) or "").strip()

            bmk_rate = (bmk / imp * 100.0) if imp > 0 else 0.0
            eng_rate = (eng / imp * 100.0) if imp > 0 else 0.0
            rows.append({
                "date": date_s,
                "text": text,
                "preview": text.replace("\n", " ")[:48],
                "link": link_s,
                "len": len(text),
                "band": length_band(text),
                "impressions": imp,
                "likes": likes,
                "bookmarks": bmk,
                "replies": rep,
                "reposts": rt,
                "engagements": eng,
                "follows": follows,
                "visits": visits,
                "expands": expands,
                "bmk_rate": round(bmk_rate, 2),
                "eng_rate": round(eng_rate, 2),
            })

    if not rows:
        return f"# CSV 分析结果\n\n未在 `{csv_path.name}` 中读取到有效推文记录。"

    tot_imp = sum(int(r["impressions"]) for r in rows)
    tot_bmk = sum(int(r["bookmarks"]) for r in rows)
    tot_likes = sum(int(r["likes"]) for r in rows)
    tot_rep = sum(int(r["replies"]) for r in rows)
    tot_fol = sum(int(r["follows"]) for r in rows)
    avg_imp = round(tot_imp / len(rows), 1)
    avg_bmk_rate = round((tot_bmk / tot_imp * 100.0) if tot_imp > 0 else 0.0, 2)

    lines: List[str] = []
    lines.append(f"# X Premium 后台数据复盘报告 ({dt.datetime.now().strftime('%Y-%m-%d %H:%M')})")
    lines.append("")
    lines.append(f"- 数据源文件：`{csv_path.name}`（共统计 **{len(rows)}** 条内容）")
    lines.append(f"- 总曝光：**{tot_imp:,}**（篇均 `{avg_imp:,}`） | 总书签：**{tot_bmk:,}**（整体书签率 `{avg_bmk_rate}%`） | 总点赞：**{tot_likes:,}** | 总回复：**{tot_rep:,}** | 新增关注：**+{tot_fol:,}**")
    lines.append("")

    # Band comparison
    lines.append("## 一、按字数档位对比（短推 vs 中长深拆贴 vs 长文）")
    lines.append("")
    lines.append("| 字数档位 | 条数 | 篇均曝光 | 篇均书签 | 书签率 | 篇均回复 | 涨粉 |")
    lines.append("| :--- | :-: | :-: | :-: | :-: | :-: | :-: |")
    for band in ["短推 (≤160字)", "中长深拆贴 (161-600字)", "长贴/长文 (>600字)"]:
        sub = [r for r in rows if r["band"] == band]
        if not sub:
            continue
        b_imp = sum(int(r["impressions"]) for r in sub)
        b_bmk = sum(int(r["bookmarks"]) for r in sub)
        b_rep = sum(int(r["replies"]) for r in sub)
        b_fol = sum(int(r["follows"]) for r in sub)
        br = round((b_bmk / b_imp * 100.0) if b_imp > 0 else 0.0, 2)
        lines.append(
            f"| {band} | {len(sub)} | {round(b_imp/len(sub),1):,} | {round(b_bmk/len(sub),1)} | {br}% | {round(b_rep/len(sub),1)} | +{b_fol} |"
        )
    lines.append("")

    # Top 5 by impressions
    lines.append("## 二、曝光 Top 5（最吃流量的选题与开头）")
    lines.append("")
    lines.append("| 曝光 | 书签 (率) | 回复 | 涨粉 | 档位 | 首行内容 |")
    lines.append("| :-: | :-: | :-: | :-: | :--- | :--- |")
    for r in sorted(rows, key=lambda x: int(x["impressions"]), reverse=True)[:5]:
        p = str(r["preview"]).replace("|", "\\|")
        lines.append(f"| {int(r['impressions']):,} | {r['bookmarks']} ({r['bmk_rate']}%) | {r['replies']} | +{r['follows']} | {r['band']} | {p} |")
    lines.append("")

    # Top 5 by bookmark rate (min 100 impressions if possible)
    eligible = [r for r in rows if int(r["impressions"]) >= 100] or rows
    lines.append("## 三、书签率 Top 5（干货密度最高、最适合做成系列或长文）")
    lines.append("")
    lines.append("| 书签率 | 书签 | 曝光 | 档位 | 首行内容 |")
    lines.append("| :-: | :-: | :-: | :--- | :--- |")
    for r in sorted(eligible, key=lambda x: float(x["bmk_rate"]), reverse=True)[:5]:
        p = str(r["preview"]).replace("|", "\\|")
        lines.append(f"| {r['bmk_rate']}% | {r['bookmarks']} | {int(r['impressions']):,} | {r['band']} | {p} |")
    lines.append("")

    # Bottom 5 by impressions
    lines.append("## 四、曝光垫底 5 条（排查：开头不够狠 / 话题太冷 / 没抓本质）")
    lines.append("")
    lines.append("| 曝光 | 书签 | 回复 | 档位 | 首行内容 |")
    lines.append("| :-: | :-: | :-: | :--- | :--- |")
    for r in sorted(rows, key=lambda x: int(x["impressions"]))[:5]:
        p = str(r["preview"]).replace("|", "\\|")
        lines.append(f"| {int(r['impressions']):,} | {r['bookmarks']} | {r['replies']} | {r['band']} | {p} |")
    lines.append("")

    return "\n".join(lines)


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(description="Analyze X Premium exported content CSV.")
    parser.add_argument("csv_file", nargs="?", help="Path to exported CSV (defaults to newest in analytics/)")
    parser.add_argument("--save", action="store_true", help="Also save Markdown report into analytics/")
    args = parser.parse_args()

    target = Path(args.csv_file) if args.csv_file else find_latest_csv()
    if not target or not target.exists():
        print("[ERROR] No CSV file found. Export CSV from X Premium -> Analytics -> Content and place it in analytics/.")
        return 1

    report = analyze_csv(target)
    print(report)

    if args.save:
        out = ANALYTICS_DIR / f"{dt.datetime.now().strftime('%Y-%m-%d')}-csv-diagnosis.md"
        out.write_text(report, encoding="utf-8")
        print(f"\n[OK] Saved report to: {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
