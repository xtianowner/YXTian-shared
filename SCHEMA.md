---
managed_by: llm-wiki-ytplus
requires_skill: 0.1.15
language: zh
agent_start_pages: [concepts/维护约定.md]
created: 2026-12-06
updated: 2026-12-07
---

# 本库规则

## 用途

筱天 XTian 公开分享的东西：读书蒸馏、做法、经验与感悟、名言、资讯、好用的工具和 skill，以及我们自己在用的采集脚本（`tools/`）。任何人都可以读、fork、拿走用。本库用 [llm-wiki-ytplus](https://github.com/xtianowner/llm-wiki-ytplus) 维护，结构照 Karpathy 的 LLM Wiki：原件 `raw/`、页面（`sources/` `concepts/` `comparisons/` `queries/`）、本文件。

## 档案类别

暂无。本库只放知识（做法、经验、对比、问答、资料摘要），不登记具体的人、机器、账号。

## 字段约定

- 每页 frontmatter 必有 `tested`，三档：
  - `外部`：借来的（书、别人的说法），我们没验证过，或者刚开始用；
  - `实测 YYYY-MM-DD`：我们真用过，写最近一次用的日期；
  - `标准`：多次用过、测过，可以照抄。
  从 `外部` 升到 `实测` 要有真实使用的日期；升到 `标准` 要写明用过几次、在哪类场景。
- `sources` 写公开可查的出处（书名、链接、「筱天自用实践」加日期），不写私人材料的路径。

## 敏感信息

本库是公开仓库，一律不放：真实人名（公开人物和书的作者除外）、公司和客户名、机器名和 IP、账号、密钥、本机路径、私人聊天和录音原文。每次提交前跑 `python3 tools/scan_private.py`，有命中不提交。

## 先问

- 新增标签、新增类别、改目录结构，先问筱天。
- 收到的贡献（Issue、PR）先过推荐门槛（见 README「怎么上推荐清单」），再写进页面。

## 导入方式

一次一份：从筱天的私有库里挑出能公开的页面，重写成去掉个人信息的公开版（不是复制）；或者整理社群的贡献。每次在 `log.md` 记一条，写明来源。

## 标签表 <!-- tag-taxonomy -->

- `reading` — 读书：一本书的摘要、书里能用的观点
- `method` — 做法：照着做的流程、SOP
- `lesson` — 经验与感悟：从做事、聊天里得出的判断
- `quote` — 名言：原话和核实过的出处
- `news` — 资讯：核实过的公开消息
- `tool` — 工具：好用的软件、skill、脚本

## 本地备注

- `tools/collectors/` 是我们自己每天在用的采集脚本，去个人化后放在这里；`tools/scan_private.py` 是提交前的隐私扫描。
