# 采集脚本

把你每天产生的原始材料按天导出成 Markdown，放进知识库的 `raw/`，再由你的 AI agent 整理进知识库。这是我们自己每天在用的脚本，去掉了个人信息后放在这里，需要就拿走用。

- 这些脚本是**可选的**。知识库本身（[llm-wiki-ytplus](https://github.com/xtianowner/llm-wiki-ytplus)）只规定原件怎么放：原件进 `raw/`，按天存，图片进 `raw/assets/`，只读你点过名的会话，对 agent 的对话只留你自己说的话。你手上有别的材料（WorkBuddy、DeepSeek、其它聊天软件的导出、Excel……），让你的 agent 照这个约定当场写一个导出脚本就行。
- 全部只读：不改云端，不替你发消息。
- 需要 Python 3.9 以上，不依赖第三方包（录音校准除外，见 plaud/README.md）。

| 目录 | 导什么 | 放进知识库哪里 |
|---|---|---|
| [agent-conversations](agent-conversations/) | 你发给 Claude Code、Codex（可选 Hermes）的话 | `raw/agents/<日期>.md` |
| [plaud](plaud/) | Plaud 录音的转写和摘要；可选音频、语音词条同步、回顾稿校准 | `raw/plaud/<日期-时间-ID>/` |
| [feishu](feishu/) | 飞书聊天、飞书知识库 | `raw/feishu/<聊天>/<日期>.md`、`raw/feishu-wiki/` |
| [common](common/) | 按天总索引：哪天有哪些原件、回顾写在哪 | `concepts/timeline.md` |

我们没放微信的采集脚本。

最急的是第一个：Claude Code 默认只保留约 30 天的会话，不导出就没了。
