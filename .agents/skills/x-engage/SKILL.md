---
name: x-engage
description: >-
  Generate 3 high-signal, non-generic reply or Quote Tweet options for an
  English or Chinese X post so the user can quickly execute their daily 5-8
  interactions and borrow traffic from larger accounts. Use when the user pastes
  a tweet to reply to or quote.
---

# X Fast Reply & Quote Tweet Assistant (`x-engage`)

3 秒把英文或中文大 V 的高热推文，转化成 3 条不尬夸、有增量视角、最容易被顶上热评前排或引发转发的回复 / 引用转发（Quote）文案。

## Execution Steps

1. **Load Voice Rules**:
   - Read `persona/voice.md` (especially Section 3 Blacklist & Section 5 Reply/Quote Rules).
   - Read the target tweet text (or context) provided by the user. Determine whether the user wants a **Reply（评论区回复）** or **Quote Tweet（引用转发到自己主页）** (if unspecified, default to providing both or asking via clear labeling).
2. **Generate 3 Distinct High-Signal Options**:
   - **选项 1（补充一手视角 / 圈内人背书）**：顺着原帖补一个英文区细节、对比数据、隐藏坑点或替代方案，展现“懂行”。
   - **选项 2（人话极简总结 / 路人收藏向）**：尤其适合引用英文长推——用 2–3 行极简中文帮大家提炼最核心的一句话结论，让中文读者看完直接点关注。
   - **选项 3（克制延伸提问 / 冲浪搭子神吐槽）**：顺着作者观点往前多推半步提一个好问题（极易触发博主回你，把你顶上热评），或用一句克制又扎心的实话戳中痛点。
3. **Hard Quality, Anti-AI-Slop & Length Checks**:
   - Apply `x-deai` rules: strictly forbid empty flattery (“太强了”“学到了”“感谢分享”), symmetrical "不是A而是B" aphorisms, and forced moral endings. Write like a sharp peer chatting in a group.
   - For Chinese-zone engagement on English tweets, write crisp natural Chinese (keep key technical terms in English like `MCP`, `Agent`, `Context`).
   - If replying under an English influencer's tweet directly, offer 1 concise idiomatic English option if helpful; otherwise default to natural Chinese for Quote Tweets & CN tweets.
   - Keep every option **short and punchy** (Replies: ideal 40–140 weighted chars; Quotes: ideal 90–220 weighted chars; hard limit ≤ 268).
   - Verify with `python scripts/deai_check.py --text "..."` and `python scripts/x_len.py --text "..."` before outputting.
4. **Output Format**:
   - Present the 3 options cleanly in fenced ` ```text ` blocks with a one-line note on *why it works*, so the user can copy-paste in 10 seconds.
