# 日志

## [2026-12-06] init | wiki created
- llm-wiki-ytplus 0.1.12
- language: zh

## [2026-12-06] create | 首版：README、规则、维护约定、贡献模板
- 本库用 llm-wiki-ytplus 维护；标签六个（读书、做法、经验与感悟、名言、资讯、工具），每页标 tested

## [2026-12-06] ingest | 第一批内容：从筱天私有库挑出的 7 页，重写成公开版
- [[review-lenses]]、[[pptx-wps-layout-drift]]、[[ai-usage-principles]]、[[sayings-and-origins]]、[[multi-model-collaboration]]、[[daily-review]]、[[douyin-open-cli]]；另写 [[self-hosted-vs-open-source]]

## [2026-12-06] create | tools/collectors：对 agent 说的话、Plaud、飞书、按天总索引的采集脚本；tools/scan_private.py

## [2026-12-07] update | 名言页补出处
- [[sayings-and-origins]]：「让 AI 知道你的一切就比你强」补上最接近的两处出处：赫拉利《未来简史》（2016）、奥尔特曼红杉 AI Ascent（2025）

## [2026-12-07] update | 和 llm-wiki-ytplus 双向绑定
- README 顶部写明姊妹仓；`requires_skill` 跟上 0.1.13
- `.github/workflows/check.yml`：每次改动、每个 PR、每周一，用 llm-wiki-ytplus 最新发布版体检 + 隐私扫描
- 那边发版前也会用新版体检本仓，过不了不发

## [2026-12-07] create | 日历接给 agent
- [[agent-calendar]]：Google 官方 Calendar MCP 怎么接、三个常用场景（记事、看今天、倒推截止日前的待办）、踩过的坑；来源筱天自用实践
- [[agent-calendar]] 改成五个场景：加「事前规划」（全局梳理、低优先级先不展开细节）、「动态更新与回顾」（倒查 3 到 7 天、没做完的往后补），加「提醒要适度」；筱天 12-07 口述
## [2026-12-07] create | 用代码做科普动画（Remotion）
- 新页 [[code-animation-explainer]]，来源：筱天自用实践（同一集两种做法对比）和公开资料。

## [2026-12-08] create | 土豆姐最火的三条提示词帖
- 新页 [[poteto-three-prompts-202612]]：三条原帖原文、中文、链接、截至 2026-12-08 的浏览量和怎么用；来源 X 原帖、程序员鱼皮公众号文章、pstack
