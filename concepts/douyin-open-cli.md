---
title: 抖音官方命令行 douyin-open-cli
type: concept
created: 2026-12-06
updated: 2026-12-06
tags: [tool]
sources: [抖音开放平台官方安装说明, 筱天实测 2026-12-05 版本 1.0.12 macOS 个人账号]
tested: 实测 2026-12-05
---

# 抖音官方命令行 douyin-open-cli

把你自己抖音视频的文字稿拿出来，放进知识库，当原始材料整理：你说过什么，哪些话题效果好。

- **发布方**：抖音开放平台（字节跳动）。安装说明：<https://lf-aihub.douyinpic.com/obj/developer/douyin-open-cli/douyin-open-cli-installation-guide.md>。把这个链接交给你的 AI agent，让它照着装。
- **实测**：2026-12-05，版本 1.0.12，macOS，个人账号。
- **现在能做的**：列出你自己的视频、取某个视频的文字稿、列出你的收藏。发布时（2026-12-03）的消息里还有搜索、发布、评论、AI 数字人，1.0.12 把这些去掉了，平台返回「API offline」。装好后用 `douyin-open-cli --help` 看当前版本有哪些功能。
- **和知识库一起用**：把视频文字稿存到 `raw/`，再像其它原始材料一样整理。
- **会碰什么**：
  - 你的抖音账号：要用抖音 App 扫码登录，只支持个人账号；
  - 登录状态存在 macOS 钥匙串里，会自己续期；
  - 装到 `~/.local/bin/douyin-open-cli` 和 `~/.agents/skills/douyin-open-cli`；
  - 每天检查一次新版本并自动更新；
  - 安装程序会校验下载文件的校验和。
- **Claude Code 用户**：Claude Code 不读 `~/.agents/skills`，要把那个目录软链进 `~/.claude/skills/`。
