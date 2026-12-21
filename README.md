# x-ai-radar

自己做中文区 AI X 账号时写的一套本地脚本和工作流，用来自动抓英文区一手动态、抓长文拆观点、检查文案里的 AI 味和字数，以及解析 X Premium 后台导出的 CSV 数据。

纯 Python 3.9+ 标准库实现，不需要 `pip install`，也不需要付费的 X API Key。

- 作者：[@sedibuilds](https://x.com/sedibuilds)（持续更新与实战反馈都在 X 上发）

## 包含什么

### 1. 5 个独立 Python 脚本（可单独命令行使用）

- `scripts/radar.py`：并发抓取 31 个英文源，过滤常见噪音后按北京时间排序输出到 `sources/radar/`。
  - 厂商官方（9）：OpenAI、Anthropic / Claude、Google AI / Gemini、xAI / Grok、NVIDIA、Meta AI、Cursor、DeepSeek
  - 行业人物与突发争议（4）：Elon Musk / Grok、Jensen Huang / NVIDIA、Yann LeCun / Sam Altman、大厂争议定向流（已过滤加密币预测与荐股稿）
  - 英文博主短帖（4）：Ethan Mollick、Nathan Lambert、Simon Willison、David Ha（附对应 X 主页链接，方便直接 Quote）
  - 社区与商业专栏（14）：Hacker News、Show HN、GitHub 近期新仓库、Product Hunt、SaaStr、Lenny's Newsletter、Ben's Bites、The Rundown AI、Latent Space、Interconnects、The Verge AI 等
  - 默认黑名单排除 `awesome-*` / `free-ai-api` 导航库、B2B 客户软文和职场吐槽，并对过于底层的硬件/内核词降权。
- `scripts/clip.py`：给任意英文/中文文章链接，提取正文存成 Markdown 放到 `sources/clippings/`。
- `scripts/deai_check.py`：用正则检查草稿里常见的中文 AI 腔和营销号套话（对称排比、套路起手式、书面过渡词、吃瓜播报词等）。
- `scripts/x_len.py`：按 X 官方权重规则算字数（中文计 2、ASCII 计 1、URL 计 23）。免费号模式硬卡 280，蓝 V 模式按短推 / 中长贴 / 长文分档，并提示首段是否过长。
- `scripts/csv_review.py`：读取 X Premium 后台导出的中/英文 CSV，按字数档位统计曝光、书签率、回复和涨粉，列出 Top 5 与 Bottom 5。

### 2. 可选工作流规则（`.agents/skills/` + `AGENTS.md`）

如果你用 Claude Code、Cursor、Codex 等支持 `SKILL.md` / `AGENTS.md` 的工具，打开仓库目录就能直接复用这套编排：

- `x-radar`：跑雷达并整理成带北京时间的选题表
- `x-long2short`：把单篇长文拆成多个独立观点，再批量展开成短推草稿
- `x-short-tweets`：单条选题写多切口变体，自动跑 `deai_check.py` 和 `x_len.py`
- `x-thread`：蓝 V 输出 X Article 长文（含标题备选与封面图思路），免费号输出 Thread
- `x-engage`：针对单条推文生成回复或 Quote 评述
- `x-deai`：按 `persona/voice.md` 清洗草稿里的 AI 味
- `x-review`：结合 `csv_review.py` 输出的数据做周复盘

## 目录结构

```text
x-ai-radar/
├── AGENTS.md
├── config.example.yaml
├── scripts/
│   ├── radar.py
│   ├── clip.py
│   ├── deai_check.py
│   ├── x_len.py
│   └── csv_review.py
├── .agents/skills/
│   ├── x-radar/
│   ├── x-long2short/
│   ├── x-short-tweets/
│   ├── x-thread/
│   ├── x-engage/
│   ├── x-deai/
│   └── x-review/
├── persona/
│   ├── persona.example.md
│   └── voice.md
├── sources/          # 雷达输出与剪藏长文（本地使用，已 gitignore）
├── drafts/           # 草稿目录（已 gitignore）
├── schedule/         # 排期目录（已 gitignore）
└── analytics/        # CSV 与周报目录（CSV 已 gitignore）
```

## 快速使用

需要 Python 3.9+，无需安装任何第三方依赖。

```bash
git clone https://github.com/sedricmu-cloud/x-ai-radar.git
cd x-ai-radar

# 可选：复制一份自己的本地配置（不复制也会直接用内置默认配置）
cp config.example.yaml config.yaml
cp persona/persona.example.md persona/persona.md
```

运行脚本：

```bash
# 抓取今日 31 源英文动态（如需代理可加 --proxy http://127.0.0.1:7890）
python scripts/radar.py

# 抓取单篇长文正文到 sources/clippings/
python scripts/clip.py "https://example.com/article"

# 扫描草稿中的 AI 腔
python scripts/deai_check.py drafts/example.md

# 检查字数（默认读取 config 中的 has_premium，免费号校验加 --free）
python scripts/x_len.py drafts/example.md
python scripts/x_len.py --free drafts/example.md

# 分析 X Premium 后台导出的 CSV（把 CSV 放到 analytics/ 下）
python scripts/csv_review.py --save
```

## 说明

- `config.yaml`、`persona/persona.md`、`sources/` 下的抓取文件、`drafts/`、`analytics/*.csv` 均已加入 `.gitignore`，防止误提交个人数据或第三方文章全文。
- 关键词权重、黑名单和 RSS 源都可以直接在 `config.yaml` 里增删。
- 欢迎提 Issue / PR，或在 X 上联系 [@sedibuilds](https://x.com/sedibuilds)。

## License

MIT
