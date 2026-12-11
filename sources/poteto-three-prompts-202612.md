---
title: 土豆姐（Lauren Tan）最火的三条提示词帖（数据截至 2026-12-08）
type: source
created: 2026-12-08
updated: 2026-12-08
tags: [quote]
sources: [X @poteto 2026-11-29、12-03、12-04 三条原帖（链接见各条）, 程序员鱼皮公众号《浏览破千万！全网刷屏的「土豆姐」提示词，核心居然这么简单？》2026-12, GitHub cursor/plugins 的 pstack（MIT 许可，0.15.51 版）]
tested: 外部
---

# 土豆姐（Lauren Tan）最火的三条提示词帖

**她是谁：** Lauren Tan，X 账号 [@poteto](https://x.com/poteto)，中文圈叫「土豆姐」。她自述在 Meta、Netflix、Cursor 做过，是 React 核心团队成员、React Compiler 的作者之一，现在在 SpaceX 旗下的 AI 团队负责 Grok Bot。她把自己每天用的提示词和技能开源成 [pstack](https://github.com/cursor/plugins/tree/main/pstack)（MIT 许可）。

**为什么看她：** 她的团队用 AI 一个月合并约 11,000 个代码改动，回滚率约 0.5%（[AI Engineer 大会官方号](https://x.com/aiDotEngineer/status/2123781659468456241)，2026-11）。程序员鱼皮的公众号文章说，她 4 个月里 X 粉丝从 3 万出头涨到近 40 万，最近半个月几条提示词帖累计超过 1,200 万浏览。

下面三条是我们在 2026-12-08 收集她 25 条原帖时浏览量最高的三条。**浏览量是 2026-12-08 傍晚（北京时间）X 页面上显示的数字**，之后还会涨。时间是北京时间。

## 1. 提示词应该带点妄想（497 万浏览）

> your prompts should feel a little delusional
>
> • make this 100x faster
> • delete half the codebase without breaking anything
> • turn every bug we've ever fixed into a property test
> • find all implicit invariants, formally prove them or find counterexamples

- **中文：** 你的提示词应该带点妄想：让它快 100 倍；删掉一半代码而不出任何问题；把我们修过的每个 bug 都变成属性测试；找出所有隐含的前提条件，证明它们，或者找出反例。
- **出处：** [x.com/poteto/status/2126754224843473374](https://x.com/poteto/status/2126754224843473374)，2026-11-29 发；2026-12-08 时 4,971,014 次浏览。
- **怎么用：** 给 AI 定目标时往高了说，它做不到会告诉你卡在哪、能做到哪一步，通常比你按自己的想象给一个保守目标得到的多。前提是有办法检查结果（见第 3 条）。

## 2. 学新词：你只能要你想象得到的东西（149 万浏览）

> learn new words. you can only ask for what you can imagine
>
> • coyote time
> • hitstop
> • impact frame
> • perceived latency
> • optimistic UI
> • graceful degradation
> • progressive disclosure
> • information scent
> • liveness
> • deadlock freedom
> • linearizability
> • vacuously true

- **中文：** 学新词。你只能要你想象得到的东西。后面列的是游戏、前端、交互、分布式系统、逻辑里的行内词，比如顿帧（hitstop，砍中的一瞬间停几十毫秒，打击感就出来了）、乐观更新（optimistic UI，点赞先变红、后台再发请求）、渐进披露（progressive disclosure，复杂选项先藏起来，用到再展开）。
- **出处：** [x.com/poteto/status/2128224903812006072](https://x.com/poteto/status/2128224903812006072)，2026-12-03 发；2026-12-08 时 1,485,887 次浏览。她在下面补了一句：可以用 pstack 的 `/reframe` 来学和用这些词。
- **怎么用：** 说不清想要什么时，直接跟 AI 说「我缺词，说不清我想要什么」，让它先教你这个领域的行话，再用这些词把需求重写一遍。她 2026-11 做游戏配乐时就是这么做的，自己完全不懂音乐。

## 3. 写给 AI 的文字越来越像负债（106 万浏览）

> increasingly feel like most if not all of the unstructured text you have in your codebase is a liability
>
> if you're being disciplined about it you should run evals. you may be surprised to see that it can hurt model performance
>
> much better to make it obvious in code so no text is needed

- **中文：** 越来越觉得，代码库里大部分（甚至全部）没有结构的文字都是负债。认真一点就该跑评测，你可能会吃惊地发现它会拖累模型的表现。最好是让代码本身一看就懂，不需要文字。
- **出处：** [x.com/poteto/status/2128593148456898836](https://x.com/poteto/status/2128593148456898836)，2026-12-04 发；2026-12-08 时 1,058,409 次浏览。
- **她紧接着给的提示词**（[x.com/poteto/status/2128595523787431957](https://x.com/poteto/status/2128595523787431957)，pstack 里叫 `/no-prose`），大意：
  1. 盘点所有写给 AI 的文字（AGENTS.md、技能、规则、架构文档），每条分三类：只是重复代码的（删）；能机械检查的（改成 lint、类型、测试，然后删掉文字）；必须靠判断的（精简后才留）。
  2. 能变成检查的先变，删掉没用的，根目录的说明只留自动检查管不到的。
  3. 剩下的做盲测：挑 1 到 2 个真实任务，事先定好淘汰线；「全套说明」「只留领域说明」「几乎不留」三组各跑 3 次，只看产出、不看是哪组，由另一个模型打分。
  4. 不达标的删掉；反复出的错变成测试或 lint，不再加文字。
- **怎么用：** 同一个错 AI 犯第二次，别再往规则文件里加一句，想办法让它根本犯不了（改结构、加检查）。她把这个排成一个倒金字塔：改代码结构 > 自动检查 > 文字规则 > 人工审。

## 相关

- [[ai-usage-principles]] — 用好 AI 的要点：交代任务、划边界、核原文、人来验收
- [[sayings-and-origins]] — 名言和查证过的出处
