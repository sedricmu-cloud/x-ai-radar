---
name: x-thread
description: >-
  Write the weekly deep-dive X Thread (5-8 tweets, each strictly validated <=
  280 weighted chars for free accounts) or X Article (when has_premium is true)
  from an English deep-dive, tool comparison, or AI business case. Use when the
  user asks to write a Thread, long post, or weekly deep dive.
---

# X Weekly Deep-Dive Thread / Article Builder (`x-thread`)

负责每周 1 篇深度高收藏内容：免费号自动输出 5–8 节精准控字 **Thread（推文串）**；开蓝 V 后自动无缝切换为 **X Articles 长文**。

## Execution Steps

1. **Load Config & Style**:
   - Read `config.yaml` (`has_premium`, `deep_format`, `safe_weighted_chars`) and `persona/voice.md`.
   - Read the target source material (from `sources/radar/`, `sources/clippings/`, or user-provided URL/text). Verify key facts/numbers so the breakdown has real depth.
2. **Branch by `has_premium` Setting**:

   ### Mode A: `has_premium: false` (Default — Thread Mode)
   - Design a **5 to 8 tweet Thread** using this high-bookmark structure:
     - **Tweet 1 (`1/N` 黄金钩子)**：强信息差或反常识结论 + 明确读者收益 + `👇`（绝不写“今天来聊聊”这种废话）。
     - **Tweet 2 (`2/N` 背景定调)**：一句话讲清为什么这件事此刻值得关注（痛点或行业现状）。
     - **Tweet 3 ~ N-1 (核心拆解)**：每条只讲 **1 个独立要点/步骤/对比/商业逻辑**，带具体数字、工具名或反差细节，让每条单独拎出来都像干货。
     - **Tweet N (`N/N` 收尾与 CTA)**：1 句冷静总结 + 轻度行动号召（引导收藏书签 + 关注账号；若涉及可返佣工具，预留评论区链接位）。
   - Wrap EVERY tweet (`1/N` to `N/N`) in its own fenced ` ```text ` block under a `### 1/N` heading.
   - Save to `drafts/YYYY-MM-DD-thread-<short-slug>.md`.
   - **Mandatory `x-deai` Polish & Dual Validation**: Run the `x-deai` skill pass to strip AI-slop phrasing, then execute BOTH `python scripts/deai_check.py drafts/YYYY-MM-DD-thread-<short-slug>.md` and `python scripts/x_len.py drafts/YYYY-MM-DD-thread-<short-slug>.md`. Fix any `SMELL` or `FAIL` block until **0 SMELL and 0 FAIL**.

   ### Mode B: `has_premium: true` (Current Default — X Articles 爆款长文模式)
   - 先过「本质三问」提炼整篇长文的骨架：**表象事件 → 各方真实利益与动机 → 核心主要矛盾 → 对普通开发者/创业者/行业的具体影响**。
   - Generate **5 high-CTR title candidates** (覆盖：反常识本质判断 / 数据强反差 / 商业算账 / 冲突张力 / 冷静观察，拒绝廉价震惊体)。
   - Draft a **1,200–2,200 Chinese character X Article** following `persona/voice.md` (短段落每段 1–3 句、清晰小标题、具体一手数据与案例对比、0 AI 翻译腔、0 排比金句堆砌、结尾自然留白或轻度互动提问)。
   - Provide **2 unified-style cover image prompts (5:2 aspect ratio)**:
     - 风格 1：极简手绘编辑插图风（米白纸感背景 + 深灰素描线条 + 单一暖黄/琥珀点缀色，高留白，无 3D、无写实油腻感）；
     - 风格 2：冷静科技杂志极简大字/几何构图风（深石板灰底色 + 锐利几何隐喻 + 一句极短中文核心金句）。
   - Save to `drafts/YYYY-MM-DD-article-<short-slug>.md` (wrap the article body inside a fenced ` ```text ` block so `deai_check.py` and `x_len.py` can validate it cleanly!).
   - **Mandatory `x-deai` Polish & Dual Validation**: Run `python scripts/deai_check.py drafts/YYYY-MM-DD-article-<short-slug>.md` and `python scripts/x_len.py drafts/YYYY-MM-DD-article-<short-slug>.md` until **0 SMELL and 0 FAIL**.
   - *(Note: If the user explicitly asks for a multi-tweet Thread even on Premium, run Mode A with `python scripts/x_len.py --free`.)*

3. **Deliver for Final Review**:
   - Present the complete draft (with `x_len.py` verification proof in Thread mode), plus 1 suggestion for an optional screenshot/chart the user can attach to Tweet 1 to boost CTR.
