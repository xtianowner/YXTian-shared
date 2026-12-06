# YXTian-shared

[![check](https://github.com/xtianowner/YXTian-shared/actions/workflows/check.yml/badge.svg)](https://github.com/xtianowner/YXTian-shared/actions/workflows/check.yml)
[![llm-wiki-ytplus](https://img.shields.io/github/v/release/xtianowner/llm-wiki-ytplus?label=llm-wiki-ytplus)](https://github.com/xtianowner/llm-wiki-ytplus)

> **姊妹仓：[llm-wiki-ytplus](https://github.com/xtianowner/llm-wiki-ytplus)**——搭知识库的方法（skill）。那边是方法，这边是用这套方法长期跑下来的样子和能拿走的内容。本仓每次改动都用那边的最新版自动体检。

筱天 XTian 公开分享的东西，需要就直接拿走用：

- **读书**：一本书读完蒸馏出的要点，和书里真能用的观点
- **做法**：我们每天在用的流程，比如每日回顾、复盘、多家模型分工
- **经验与感悟**：做事、聊天里得出的判断
- **名言**：原话，加上查证过的出处
- **资讯**：核实过的公开消息
- **工具**：好用的 skill 和软件，以及我们自己在用的采集脚本（[`tools/collectors/`](tools/collectors/)）

## 这个仓库本身就是一个知识库

它用 [llm-wiki-ytplus](https://github.com/xtianowner/llm-wiki-ytplus) 维护：结构照 Andrej Karpathy 的 LLM Wiki，由 AI agent 负责写和维护，人负责找材料、提问、拍板。想知道这套方法长期跑下来是什么样子，看这个仓库就行。

- `index.md`：目录，一页一行，先看这里
- `concepts/`：做法、经验、名言、工具，按主题一页
- `comparisons/`：对比
- `queries/`：问出来、值得留的回答
- `sources/`：一本书、一篇资料一页摘要
- `log.md`：什么时候加了什么
- `SCHEMA.md`：本库的规则

## 从哪学起

1. 读 Karpathy 的原文：[英文原文](https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f)，中文翻译在 llm-wiki-ytplus 的 `references/karpathy-llm-wiki.zh.md`。
2. 看 llm-wiki-ytplus 的 README，照着让你的 AI agent 装上 skill，搭一个你自己的私有知识库。
3. 回来翻这个仓库：做法拿去照着用，脚本拿去改成你自己的。

## 每页的 `tested`：能不能放心照抄

每页开头都标了一档：

| 档 | 意思 |
|---|---|
| `外部` | 借来的（书、别人的说法），我们自己还没验证过，或者刚开始用 |
| `实测 YYYY-MM-DD` | 我们真用过，日期是最近一次用的时候 |
| `标准` | 多次用过、测过，可以照抄 |

## 怎么上推荐清单

一个 skill 或工具要写进来，五条都得满足：

1. 有人在真实工作里用过，觉得有用。
2. 来自发布方本身（官方账号或官方仓库），不是转手的副本。
3. 运行它的安装程序之前先读过，写清它能做什么、会碰什么（账号、装到哪里、会不会自动更新）。
4. 在真实账号或机器上测过，写明测试日期。发布方大改版就重测；不值得装了就撤下。
5. 写成一页，标 `tested`，在 `log.md` 记一条。

## 怎么参与

开一个 Issue，选一种模板：

- **推荐一个 skill 或工具**：照上面五条写
- **报一个坑**：照着本库做却不对的地方
- **分享一个做法**：你用顺了的流程或读书心得

PR 也欢迎。请不要提交任何人的私人信息。维护时每次提交前都跑 `python3 tools/scan_private.py`。

---

署名：筱天 XTian
