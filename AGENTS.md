# Workspace Rules (AGENTS.md)

本仓库用于 X（Twitter）内容选题、撰写、质检与数据复盘。

## 写作与质检约束
1. 动笔前先读取 `config.yaml`（若不存在则读 `config.example.yaml`）和 `persona/voice.md`。
2. 事件与行业动态评述不做浅层吃瓜复述（禁用“炸了个大瓜 / 捅了马蜂窝 / 把好牌打烂了 / 捏把汗”），先厘清三点：**当事方动机、反对方痛点、背后的主要矛盾**。
3. 所有推文、长文与回复草稿落盘前必须过 `x-deai` 清洗，并连续运行两条脚本检查：
   - `python scripts/deai_check.py <文件路径>` → 要求 `0 SMELL`
   - `python scripts/x_len.py <文件路径>` → 免费模式（`has_premium: false`）硬控 280 权重字符；蓝 V 模式核对字数档位与前 3 行钩子长度。
4. 选题排除项：不做职场吐槽，不选免费 AI API / Awesome 导航库，不写震惊体和翻译腔。

## 技能目录（`.agents/skills/`）
- `x-radar`：运行 `scripts/radar.py` 并整理带北京时间的选题表
- `x-long2short`：单篇长文拆解为 8–12 个独立观点并批量生成变体
- `x-short-tweets`：单条选题生成多切口短推或蓝 V 中长贴
- `x-thread`：蓝 V 输出 X Article 长文（含标题备选与 5:2 封面图描述）；免费号输出 Thread
- `x-engage`：针对目标推文生成 3 条有增量视角的回复或 Quote 评述
- `x-deai`：对已有文案做去 AI 味改写
- `x-review`：结合 `scripts/csv_review.py` 或 `analytics/weekly-log.md` 做周复盘并更新 `persona/voice.md`
