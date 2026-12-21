---
name: x-radar
description: >-
  Run the automated English AI frontier, Big-Lab official release, and indie
  business radar script, ruthlessly filter out obscure low-level geek noise and
  PR fluff, and output a Big-Lab Digest + Top 12-15 high-virality editorial
  selection table with Beijing publish timestamps. Use when the user asks to
  fetch daily English AI news, check OpenAI/Claude/Google/Grok releases, or find
  today's X tweet topics.
---

# X 极简高传播选题雷达 (`x-radar`)

把英文区大厂一手动态、顶流博主观点和真实 AI 商业案例，过滤掉所有底层极客冷门题和公关软文，输出一份 **总编 1 分钟能直接拍板** 的极简选题单。

## Execution Steps

1. **Read Config & Persona**:
   - Read `config.yaml` and `persona/persona.md`.
2. **Run the Radar Script**:
   - Execute `python scripts/radar.py` in the project root.
   - Read the generated `sources/radar/YYYY-MM-DD-radar.md`.
3. **Ruthless Editorial Filtering（「中文 X 泛科技 3 秒看懂」一票否决线）**:
   - **必须枪毙的题**：
     - 需要科普 2 个以上底层概念才能听懂的极客/学术/硬件题（如 LoRA adapter、ontology、kernel、逆向编译、论文评估框架）；
     - 枯燥的大厂安全合规/B2B 客户软文（如某电信/茶饮公司接入 ChatGPT 的宣传稿）；
     - 免费 AI API / Awesome 白嫖导航合集、职场裁员吐槽。
   - **优先保留的题（必须满足 3 条中的至少 2 条）**：
     - **3 秒有画面感或强反差**（例如：喂一段假视频生成真游戏、17 MB 开源平替大厂新功能）；
     - **天然带社交货币 / 争议 / 搞钱嗅觉**（例如：普通人/小团队真实收入案例、戳破行业共识的顶流暴论、大厂格局变化）；
     - **可直接借势引用（Quote）**（英文顶流或大厂官方一手原帖，自带视频/截图/信用背书）。
4. **Output Format（高密度 12–15 条精选池 + 精确北京时间）**:
   - **第一部分：几大 AI 厂商一手最新动态速览**：
     - 从雷达 Section 1 提炼 **OpenAI / Anthropic (Claude) / Google (Gemini) / xAI (Grok) / NVIDIA / Meta / DeepSeek / Cursor** 近期真正有产品/模型实质更新的条目，**每条必须标明北京时间（`MM-DD HH:MM`）**，附原文与官方 X 号直达链接。
   - **第二部分：今日精选高传播选题池（Top 12–15 条 · 蓝 V 三档形态标注）**：
     - 必须优先把 **硅谷巨头交锋与大瓜（马斯克 / 黄仁勋 / 英伟达 / 杨立昆 / Sam Altman / 大厂抵制争议）** 置顶，绝不漏掉高流量争议话题！
     - Markdown 表必须包含发布时间与三档形态建议：`| # | 发布时间(北京) | 推荐级 | 中文核心（一句话看懂本质与看点） | 板块 | 蓝V建议形态 | 原文/引用直达 |`
     - **蓝 V 三档形态标注规则**（当 `has_premium: true` 时强制使用）：
       - `轻引用/快讯`（100–180字：适合快速 Quote 英文大 V 或单点神吐槽）
       - `中长深拆贴`（300–500字：前 3 行钩子 + 拆透动机/利益/主要矛盾，专攻蓝 V 高停留时长）
       - `X Article 长文母题`（1,200–2,200字：有完整博弈链条或多事件联动的重磅深度母题，每周标出 1–2 个）
   - **第三部分：1 句拍板引导**：
     - 顺手点出今天**最热乎（24h 内）必发 2–3 条** + **本周最适合打成 X Article 长文的 1 个母题**，再请总编直接回复编号进入 `x-short-tweets` / `x-thread` / `x-long2short`。
