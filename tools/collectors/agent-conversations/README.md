# 对 agent 说的话

你对 AI agent 说的话，是你的偏好和决定说得最直白的地方，也是没有录音、没有聊天记录的人最现成的原始材料。

## 做什么

读本机 Claude Code 和 Codex 的会话记录，只留你自己发出去的话（不要 agent 的回复、工具输出、系统提示、脚本调用、子 agent），按天写成一份 Markdown。粘贴的大段内容只留开头 300 字，并注明一共多少字。

可选：用 ssh 只读查询远端机器上的 Hermes Agent。

## 怎么跑

```bash
python3 agent_export.py --out ~/my-wiki/raw/agents                  # 最近 3 天
python3 agent_export.py --out ~/my-wiki/raw/agents --since 2026-11-01
python3 agent_export.py --out ~/my-wiki/raw/agents --tz Asia/Shanghai
python3 agent_export.py --out ~/my-wiki/raw/agents --hermes-ssh myserver --hermes-db /opt/hermes/data
```

- Claude Code：默认找 `~/.claude/projects` 和 `$CLAUDE_CONFIG_DIR/projects`；在别处的用 `--claude-dir` 加。
- Codex：默认 `~/.codex`，可用 `--codex-dir` 换。
- `--no-claude`、`--no-codex` 关掉某一个。

## 输出

`<--out>/<YYYY-MM-DD>.md`：按工具、会话分组，每条前面是时间。`state.json` 记每天导过多少条。原件被工具清掉以后，再跑也不会把已导出的那天变少。

## 和知识库怎么对上

`--out` 直接指向知识库的 `raw/agents/`。整理某一天时，让 agent 读这一天的文件，看你那天在推什么、定了什么，再更新人物、项目、知识页。建议每天或每周跑一次。
