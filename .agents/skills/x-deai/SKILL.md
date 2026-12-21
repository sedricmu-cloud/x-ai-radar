---
name: x-deai
description: >-
  Remove Chinese AI-generated stiffness ("AI味"), symmetrical aphorisms,
  marketing-bot openers, and formulaic four-part structures from X tweet drafts,
  Quote Tweets, replies, or Threads so they read like an authentic human insider.
  Use directly when the user asks to humanize/de-AI tweets, and automatically as
  the mandatory final polish step inside x-short-tweets, x-thread, and x-engage.
---

# X 去 AI 味精修引擎 (`x-deai`)

把“一眼 AI 写的假文案”，强行洗成**像真人在微信群或推特随手发出去的克制人话**。

## 何时触发
1. 用户直接扔来一段草稿，要求“去 AI 味 / 改得像真人 / 太假了重写”；
2. 作为 `x-short-tweets`、`x-thread`、`x-engage` 生成初稿后的**强制后置质检工序**（不洗完不交稿）。

## 5 步手术刀清洗流程

### Step 1：先跑机械扫描（硬拦截）
如果输入是草稿文件，先运行：
`python scripts/deai_check.py <文件路径>`
把所有命中的 `[SMELL]` 标记列为必改项。

### Step 2：逐条执行「6 刀去假手术」
就算机械扫描通过，也要按以下 6 刀做语义重塑：
1. **砍对称金句**：删掉一切「不是 A 而是 B」「从来不在 A 而在 B」「X 比 Y 更值钱」「一边是…另一边是…」句式，拆成不对称的大白话。
2. **砍结尾强行升华**：把最后一句“上价值 / 写格言 / 讲护城河”的鸡汤直接删掉或换成克制的自然收尾（陈述具体后果、随口一句冷反应、或留白不总结）。
3. **砍营销号开场**：删掉“建议先点书签”“值得看一眼”“给所有人提了个醒”“很多人以为”“今天火了两条新闻”。第一句直接扔出**具体人名、产品名、原话或反差事实**。
4. **砍过渡连词与列表强迫症**：删掉“原因很简单”“直接后果是”“本质上”“不仅如此”；除非真的在列纯客观对比，否则把 `• 1 / 2 / 3` 和结尾 `👇` 拆回自然短句。
5. **降维成口语聊天感**：把书面名词动词化（例：“商业变现面临渠道断供风险” → “流量全攥在别人手里，说踢你就踢你”；“引发社区广泛热议” → “HN 评论区今天直接吵翻了”）。
6. **打散结构避免同质化**：同一批输出的多条推文，必须混用 `persona/voice.md` 里的 4 种原生结构（引用+补一刀 / 无连词短句连击 / 细节切入吐槽 / 极简笔记本），绝不能长得像同一个模板批产的。

### Step 3：朗读自检（最高标准）
改完后默念一遍，问自己两个问题：
- **“一个真实懂技术的人，会这样在 X 上发推吗？”**
- **“把博主名字遮住，这像不像公众号/GPT 批产的？”**
只要有一丁点“端着 / 表演 / 写作文”的感觉，继续砍字、换更平实的词。

### Step 4：双脚本强制验证
把清洗后的终稿写回文件，连续运行两条硬校验：
```powershell
python scripts/deai_check.py <文件路径>
python scripts/x_len.py <文件路径>
```
必须同时达到 **`0 SMELL`** 且 **`0 FAIL`**（免费号每条 ≤ 268 权重字符）才允许交付给用户。
