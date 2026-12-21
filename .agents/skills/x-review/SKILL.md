---
name: x-review
description: >-
  Analyze weekly X performance from analytics/weekly-log.md (or X Premium CSV
  exports once upgraded), diagnose what topics and psychological angles worked,
  and iteratively upgrade persona/voice.md and config.yaml. Use when the user
  asks for a weekly review or wants to optimize their X strategy from real data.
---

# X Weekly Review & System Optimizer (`x-review`)

每周花 2 分钟完成闭环复盘，把实战数据直接沉淀进 `persona/voice.md` 和 `config.yaml`，让整套内容流水线越跑越准。

## Execution Steps

1. **Ingest Performance Data**:
   - Read `config.yaml` and `persona/voice.md`.
   - If `has_premium: true` (current default): Look for exported `.csv` files in `analytics/` (from X Premium → Analytics → Content → Download CSV). Run:
     `python scripts/csv_review.py --save`
     Read the generated KPI breakdown, **length-band performance (`短推 vs 中长深拆贴 vs 长文`)**, Top 5 impressions, Top 5 bookmark-rate, and Bottom 5 posts!
   - If no `.csv` exists yet (or `has_premium: false`): Fall back to `analytics/weekly-log.md` (or normalize raw stats pasted by the user in chat).
2. **Diagnostic Analysis (4 Core Lenses)**:
   - **字数档位胜率**：在蓝 V 下，`轻短推/引用`、`中长深拆贴 (161-600字)`、`X Article 长文` 哪一档的**篇均曝光、书签率和涨粉转化**最高？
   - **板块与本质深度命中率**：本周 `大厂一手 / 巨头交锋 / 博主引用 / 商业变现` 哪个板块最吸精准粉？是否需要调整 `config.yaml` 里的 `content_mix` 或信息源权重？
   - **折叠线前 3 行钩子拆解**：对比 Top 5 和 Bottom 5 的前 3 行，总结 2 条被数据验证高展开率的开头结构 + 2 条以后禁用的平庸开头。
   - **变现与放量节奏建议**：评估当前曝光与互动势能，给出下周 X Article 选题方向、以及是否适合开始挂载 AI 工具 Affiliate / 接首单合作。
3. **Generate Next Week's Action Plan**:
   - Save a concise weekly report to `analytics/YYYY-WXX-review.md` containing:
     - 核心结论（3 条以内）
     - 下周内容配比与视角倾斜建议
     - 下周推荐重点深挖的 1 个 Thread 方向
4. **Upgrade System Files (With User Confirmation)**:
   - Append the verified learnings directly into `persona/voice.md` under `## 6. 实战迭代记录` (with week tag).
   - If `config.yaml` keywords, RSS weights, or cadence should be tuned, propose the exact diff and apply once confirmed (or apply immediately if the user asked to optimize directly).
