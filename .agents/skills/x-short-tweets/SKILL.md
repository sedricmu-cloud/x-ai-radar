---
name: x-short-tweets
description: >-
  Transform selected radar topics, clipped articles, or raw notes into
  multi-angle short tweet variants matching the user's voice.md persona, with
  mandatory X 280-weighted-character validation. Use when the user selects
  topics for short tweets, asks to write tweets, or wants to schedule posts.
---

# X Multi-Angle Short Tweet Generator (`x-short-tweets`)

把总编选中的情报或剪藏素材，按「1 选题 × 3 种心理触发视角」拆解成可直接发布的短推变体池，并严格通过免费号字数校验。

## Execution Steps

1. **Load Rules & Material**:
   - Read `config.yaml` (`has_premium`, `safe_weighted_chars`, `variants_per_topic`) and `persona/voice.md` (mandatory!).
   - Read the source material referenced by the user (today's `sources/radar/YYYY-MM-DD-radar.md`, a file in `sources/clippings/`, or pasted text/URL).
   - If the radar snippet is brief and the topic is technical, use `search_web` or read the source details first so every claim, number, or tool name is 100% accurate.
2. **Multi-Angle & Multi-Tier Divergence（1 选题 × 3 种本质切口）**:
   - **深度铁律（必过三问）**：凡涉及大厂动态、大佬交锋、商业争议，必须先在脑中拆透 **① 当事方真实利益动机 ② 反对方痛点与底线 ③ 背后的主要矛盾**，绝不做浅层吃瓜播报。
   - When `has_premium: true` (蓝 V 模式), generate 3 distinct formats/angles per topic:
     - **变体 A（轻短推 / 引用评述，100–180 汉字）**：快节奏切入，最适合一键 Quote 英文原推补一刀。
     - **变体 B（蓝 V 中长深拆贴，300–500 汉字，主力爆款形态！）**：前 3 行（约 80–100 字，位于「显示更多」折叠线之上）直接抛出最强反差或核心矛盾，折叠线下方冷静拆清「动机 → 利益冲突 → 终局判断」，拉满停留时长。
     - **变体 C（商业算账 / 结构化冷静观察，180–320 汉字）**：算清钱、算力、流量入口或时间账，主打高书签收藏率。
   - When `has_premium: false`: keep all 3 variants strictly within 120–265 weighted characters.
   - **Never repeat the same template** across variants; keep Emoji at 0 (max 1).
3. **Mandatory `x-deai` Polish & Save**:
   - Apply the `x-deai` skill's 6-cut surgical rewrite to strip every symmetrical aphorism ("不是A而是B"), shallow gossip phrase ("炸了个大瓜/把好牌打烂了/捅了马蜂窝"), forced moral ending, marketing opener, and robotic transition.
   - Save all variants to `drafts/YYYY-MM-DD-short-tweets.md` with fenced ` ```text ` blocks.
4. **Mandatory Dual Validation (`deai_check.py` + `x_len.py`)**:
   - Run BOTH commands:
     `python scripts/deai_check.py drafts/YYYY-MM-DD-short-tweets.md`
     `python scripts/x_len.py drafts/YYYY-MM-DD-short-tweets.md`
   - Must pass **`0 SMELL`** and **`0 FAIL`** (in Premium mode, verify `SHORT / MID-DEEP` tiers and ensure no long-first-paragraph fold warning!).
5. **Present to Editor-in-Chief**:
   - Show a compact summary table (`选题 | 变体 A 视角 | 变体 B 视角 | 变体 C 视角 | 字数状态`) plus the clickable link to the draft file and the ready-to-pick variants.
   - Ask the user which variants to lock into `schedule/YYYY-WXX-schedule.md` (and if they confirm, write/append the chosen tweets with recommended China-time posting slots like `08:30` / `12:30` / `21:30`).
