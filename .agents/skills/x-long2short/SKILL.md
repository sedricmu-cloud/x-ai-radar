---
name: x-long2short
description: >-
  Deconstruct a single high-density English or Chinese long article (from URL or
  sources/clippings/) into 8-12 independent viral short-tweet viewpoints
  ("一鱼多吃"), let the user pick 3-5 viewpoints, then batch-generate multi-angle
  de-AI-ified short tweet variants (e.g., 5 topics x 3 angles = 15 tweets) with
  mandatory deai_check.py and x_len.py validation plus weekly scheduling. Use
  when the user wants to extract multiple short tweets from a long article or
  URL, or build a multi-day tweet inventory.
---

# X 长文一鱼多吃拆解引擎 (`x-long2short`)

把 **1 篇高含金量英文/中文深度长文**，按「抓正文 → 榨观点打分表 → 总编勾选 → 1 观点 × 3 视角批量变体 → `x-deai` 去 AI 味 + 双校验 → 写入排期表」的 5 步流水线，一次拆出足够发 2–5 天的常青干货短推库存。

## 5 步执行流程

### Step 1：获取长文正文
- 如果用户给的是 **URL**（例如雷达里的英文专栏链接、Substack、博客或任意文章）：
  - 先运行 `python scripts/clip.py "<URL>"` 自动抓取正文保存到 `sources/clippings/YYYY-MM-DD-<slug>.md`。
  - 如果正文被付费墙拦住或提取过短（< 500 字符），明确告知用户，建议换一篇或直接粘贴原文到 `sources/clippings/`。
- 如果用户指定的是 `sources/clippings/` 下已有文件（或直接粘贴了一大段文章），直接读取全文。
- 同步读取 `config.yaml`、`persona/persona.md` 和 `persona/voice.md`。

### Step 2：榨干独立观点内核（输出总编打分表）
读完长文后，**彻底打碎原文结构**，从中提炼 **8–12 个彼此独立、单独拎出来就能发一条推文的「观点内核」**（严禁把同一观点拆成两句凑数，严禁保留需要科普 3 个概念的底层冷门细节）。

输出清晰打分表供总编勾选：
`| # | 观点内核（中文大白话，一眼看懂反差/价值） | 推特潜力 | 触发心理与传播理由 |`

- 推特潜力分级：`★★★`（最容易爆转/引争论/高书签）、`★★`（稳健干货）、`★`（补充备选）。
- 在表格下方直接给出 **总编推荐 Top 5 组合**（例如：`建议直接勾 1、2、4、6、8，覆盖反常识+商业+工具，1 篇文章顶 2 天发推量`），然后停下来等用户拍板编号（若用户已提前说“直接帮我选最好的 5 个出稿”，则无缝进入 Step 3）。

### Step 3：多视角发散（N 个观点 × 3 种真人切口）
对总编选中的每个观点（默认 5 个），按 `persona/voice.md` 的本质拆解要求与不同切入角度，各写 **3 条不同感觉的变体**（例如 `5 观点 × 3 视角 = 15 条变体`）：
- **蓝 V 模式（`has_premium: true`）**：不再被 130 汉字硬截断，每个观点可自然混搭 **2 条轻短推（100–180 汉字）+ 1 条中长深拆贴（260–420 汉字，讲透逻辑和商业算账）**；
- **免费模式（`has_premium: false`）**：每条严格控制在 120–265 权重字符；
- 同一批产出的多条推文，**禁止长得像同一个四段式模板**，Emoji 默认 0 个（最多 1 个）。

### Step 4：强制 `x-deai` 去 AI 味手术 + 双脚本硬校验
1. 严格按 `x-deai` Skill 的 6 刀手术逐条清洗（砍“不是A而是B”排比金句、砍结尾强行升华、砍营销号起手式、砍书面过渡词）。
2. 保存到 `drafts/YYYY-MM-DD-长文拆短推-<slug>.md`（每条用 ` ```text ` 代码块包裹，上方带清晰 `### 观点X - 变体A（切口名）` 标题）。
3. **连续运行双校验**：
   ```powershell
   python scripts/deai_check.py drafts/YYYY-MM-DD-长文拆短推-<slug>.md
   python scripts/x_len.py drafts/YYYY-MM-DD-长文拆短推-<slug>.md
   ```
   必须达到 **`0 SMELL`** 且 **`0 FAIL`**，任何不达标立即重写复检。

### Step 5：交付汇总表 & 一键写入排期库
- 给用户展示简洁总览表（`观点 | 变体 A | 变体 B | 变体 C | 校验状态`）与草稿文件链接；
- 询问用户每个观点挑哪条（如 `1A、2B、4A、6C、8A 排进这周排期`），确认后自动追加写入 `schedule/YYYY-WXX-schedule.md`（按北京时间 `08:30 / 12:30 / 18:30 / 21:30` 排好档期，复制粘贴即发）。
