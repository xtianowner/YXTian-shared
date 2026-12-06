#!/usr/bin/env python3
"""把你和 AI agent 的对话里「你自己发出去的话」按天导出，作为知识库的原始材料（raw/agents/）。

只读，来源：
  claude  Claude Code 会话（*.jsonl）。默认找 ~/.claude/projects 和 $CLAUDE_CONFIG_DIR/projects，
          可用 --claude-dir 再加。只要命令行 / 桌面端你亲手发的；`claude -p` 这类脚本调用、子 agent、
          工具结果、系统提示不要。
  codex   Codex 会话（~/.codex/sessions、~/.codex/archived_sessions，可用 --codex-dir 换）。
          只要 TUI / Desktop 你发的；`codex exec`、子 agent 不要。
  hermes  可选：远端机器上的 Hermes Agent（state.db），经 ssh 只读查询。默认不开，
          用 --hermes-ssh <主机> --hermes-db <数据目录>（可重复）打开。

只导你的输入，不导 agent 的回复。粘贴的大段内容只留开头，注明一共多少字。
输出：<--out>/<YYYY-MM-DD>.md，每天一份，按工具 → 会话分组。时区默认本机，可用 --tz 指定。
Claude Code 默认只保留约 30 天的会话；已经导出的日子不会因为原件被清掉而变少：
新导出的条数少于已有的，就保留旧文件。所以建议每天或每周跑一次。

用法：
  python3 agent_export.py --out ~/my-wiki/raw/agents                 # 最近 3 天
  python3 agent_export.py --out ~/my-wiki/raw/agents --since 2026-11-01
  python3 agent_export.py --out raw/agents --hermes-ssh myserver --hermes-db /opt/hermes/data
"""
from __future__ import annotations

import argparse
import glob
import hashlib
import json
import os
import re
import subprocess
import sys
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

HOME = Path.home()
SH = datetime.now().astimezone().tzinfo  # 用 --tz 覆盖


def set_tz(name: str | None) -> None:
    global SH
    if name:
        from zoneinfo import ZoneInfo
        SH = ZoneInfo(name)
PASTE_KEEP = 300

CLAUDE_ROOTS = [str(HOME / ".claude/projects")] + (
    [str(Path(os.environ["CLAUDE_CONFIG_DIR"]).expanduser() / "projects")] if os.environ.get("CLAUDE_CONFIG_DIR") else [])
CODEX_HOME = HOME / ".codex"
CLAUDE_OK_ENTRY = {"cli", "claude-desktop"}
CLAUDE_SKIP_PREFIX = ("<local-command", "<system-reminder", "<task-notification", "Caveat:", "[Request interrupted",
                      "<bash-stdout", "<bash-stderr", "This session is being continued")
CODEX_SKIP_PREFIX = ("<environment_context", "# AGENTS.md instructions", "<user_instructions", "<permissions",
                     "<task-notification", "<hook_prompt", "<send_user_message", "<image", "</image>", "<turn_aborted",
                     "<user_shell_command", "<subagent")
HERMES_SOURCES = ("local", "gui", "cli", "tui")
HERMES_DIRS: list[str] = []
HERMES_HOST = ""
TOOL_NAME = {"claude": "Claude Code", "codex": "Codex", "hermes": "Hermes"}


# 网关 / 工具自动塞进「用户消息」里的通知，不是你写的，整条不要
NOISE_PREFIX = ("[ASYNC DELEGATION", "[CONTEXT COMPACTION", "[IMPORTANT:", "[Background process", "[external unsupported block",
                "[Your active task list", "[kanban", "[Cronjob", "[System", "[SYSTEM")
# 客户端自动附带的上下文块，删掉块本身，保留你写的其余部分
AUTO_BLOCKS = ("system-reminder", "in-app-browser-context", "skill", "recommended_plugins", "bash-stdout", "bash-stderr",
               "local-command-stdout", "local-command-stderr", "environment_context")


def clean(text: str) -> str:
    if text.lstrip().startswith('[{"type"'):  # Hermes 网页端把文字和附件存成 JSON 列表
        try:
            parts = json.loads(text)
            text = "\n".join(x.get("text", "") if x.get("type") == "text" else f"〔{'图片' if x.get('type') == 'image' else '文件'}：{x.get('name', '')}〕"
                             for x in parts if isinstance(x, dict))
        except ValueError:
            pass
    text = re.sub(r"\[OUT-OF-BAND USER MESSAGE[^\]]*\]\s*(.*?)\s*\[/OUT-OF-BAND USER MESSAGE\]", r"\1", text, flags=re.S)
    if text.lstrip().startswith(NOISE_PREFIX + ("[Request interrupted",)) or "[INTERNAL NOTIFICATION" in text:
        return ""
    for tag in AUTO_BLOCKS:
        text = re.sub(rf"<{tag}\b[^>]*>.*?</{tag}>", "", text, flags=re.S)
    text = re.sub(r"<bash-input>(.*?)</bash-input>", lambda m: "! " + m.group(1).strip(), text, flags=re.S)
    text = re.sub(r"\[The user sent an image~ Here's what I can see:\s*(.*?)\]\s*(\[If you need a closer look[^\n]*\]?)?",
                  lambda m: "〔图片：" + m.group(1).strip().replace("\n", " ")[:120] + "〕", text, flags=re.S)

    def paste(m: re.Match) -> str:
        body = m.group(1).strip()
        return body if len(body) <= PASTE_KEEP else f"〔粘贴，共 {len(body)} 字〕{body[:PASTE_KEEP]}…"

    text = re.sub(r"<pasted_content[^>]*>(.*?)</pasted_content[^>]*>", paste, text, flags=re.S)
    cmd = re.match(r"\s*<command-name>(.*?)</command-name>.*?(?:<command-args>(.*?)</command-args>)?", text, flags=re.S)
    if cmd:  # 你敲的斜杠命令，只留命令和参数
        return f"{cmd.group(1).strip()} {(cmd.group(2) or '').strip()}".strip()
    return text.strip()


def keep(text: str, skip: tuple) -> bool:
    return bool(text) and not text.lstrip().startswith(skip)


# ---------- Claude Code ----------
def claude_items(since: float) -> list[dict]:
    items = []
    for root in dict.fromkeys(CLAUDE_ROOTS):
        for dp, _, files in os.walk(root):
            if "/subagents" in dp:
                continue
            for f in files:
                p = os.path.join(dp, f)
                if not f.endswith(".jsonl") or os.path.getmtime(p) < since:
                    continue
                entry, title, cwd, rows = None, None, None, []
                for line in open(p, errors="ignore"):
                    try:
                        r = json.loads(line)
                    except ValueError:
                        continue
                    entry = entry or r.get("entrypoint")
                    cwd = cwd or r.get("cwd")
                    if r.get("type") == "summary":
                        title = r.get("summary") or title
                    if r.get("type") == "custom-title":
                        title = r.get("customTitle") or title
                    if r.get("type") != "user" or r.get("isMeta") or r.get("isSidechain") or r.get("isCompactSummary"):
                        continue
                    c = (r.get("message") or {}).get("content")
                    if isinstance(c, list):
                        if any(isinstance(x, dict) and x.get("type") == "tool_result" for x in c):
                            continue
                        c = "\n".join(x.get("text", "") for x in c if isinstance(x, dict) and x.get("type") == "text")
                    raw = c or ""
                    if not keep(raw, CLAUDE_SKIP_PREFIX):
                        continue
                    text = clean(raw)
                    if text and r.get("timestamp"):
                        rows.append((r["timestamp"], text))
                if entry not in CLAUDE_OK_ENTRY:
                    continue
                where = (cwd or "").replace(str(HOME), "~")
                session = f"{title} · {where}" if title else where or Path(p).stem[:8]
                for ts, text in rows:
                    items.append({"tool": "claude", "ts": iso(ts), "session": session, "sid": Path(p).stem, "text": text})
    return items


# ---------- Codex ----------
def codex_lines(p: str):
    if p.endswith(".zst"):
        out = subprocess.run(["zstd", "-dc", p], capture_output=True)
        return out.stdout.decode("utf-8", "ignore").splitlines()
    return open(p, errors="ignore")


def codex_items(since: float) -> list[dict]:
    items = []
    files = glob.glob(str(CODEX_HOME / "sessions/*/*/*/*.jsonl")) + glob.glob(str(CODEX_HOME / "archived_sessions/*.jsonl*"))
    for p in files:
        if os.path.getmtime(p) < since:
            continue
        src = orig = cwd = None
        rows = []
        for line in codex_lines(p):
            try:
                r = json.loads(line)
            except ValueError:
                continue
            pl = r.get("payload") if isinstance(r.get("payload"), dict) else {}
            if r.get("type") == "session_meta":
                src, orig, cwd = pl.get("source"), pl.get("originator"), pl.get("cwd")
                continue
            texts = []
            if r.get("type") == "response_item" and pl.get("type") == "message" and pl.get("role") == "user":
                texts = [x.get("text") or "" for x in pl.get("content", []) if isinstance(x, dict)]
            elif r.get("type") == "event_msg" and pl.get("type") == "user_message":
                texts = [pl.get("message") or ""]
            for t in texts:
                if keep(t.strip(), CODEX_SKIP_PREFIX):
                    text = clean(t)
                    if text and r.get("timestamp"):
                        rows.append((r["timestamp"], text))
        if isinstance(src, dict) or src == "exec" or orig == "codex_exec":
            continue
        where = (cwd or "").replace(str(HOME), "~")
        label = f"{orig or 'codex'} · {where}" if where else (orig or "codex")
        for ts, text in rows:
            items.append({"tool": "codex", "ts": iso(ts), "session": label, "sid": Path(p).name[:40], "text": text})
    return items


# ---------- Hermes（可选，远端） ----------
HERMES_REMOTE = r'''
import sqlite3, json, glob, sys
since = float(sys.argv[1]); dirs = json.loads(sys.argv[2]); ok = tuple(json.loads(sys.argv[3])); out = []
for d in dirs:
    for db in [d + "/state.db"] + glob.glob(d + "/profiles/*/state.db"):
        try:
            c = sqlite3.connect("file:" + db + "?mode=ro", uri=True)
            q = ("select s.id, s.source, coalesce(s.title, s.display_name, ''), coalesce(s.profile_name, ''), m.timestamp, m.content "
                 "from messages m join sessions s on s.id = m.session_id where m.role = 'user' and m.timestamp >= ?")
            for sid, src, title, prof, ts, content in c.execute(q, (since,)):
                if src in ok and isinstance(content, str):
                    out.append([db, sid, src, title, prof, ts, content])
        except Exception as e:
            print("ERR", db, e, file=sys.stderr)
print(json.dumps(out, ensure_ascii=False))
'''


def hermes_items(since: float) -> list[dict]:
    if not HERMES_HOST or not HERMES_DIRS:
        return []
    cmd = ["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=10", HERMES_HOST,
           "python3 - " + " ".join(sh_quote(x) for x in (str(since), json.dumps(HERMES_DIRS), json.dumps(HERMES_SOURCES)))]
    r = subprocess.run(cmd, input=HERMES_REMOTE, capture_output=True, text=True, timeout=180)
    if r.returncode != 0:
        print(f"Hermes：连不上 {HERMES_HOST} 或查询失败，这次跳过：" + r.stderr.strip()[:200])
        return []
    items, last = [], {}
    for db, sid, src, title, prof, ts, content in json.loads(r.stdout or "[]"):
        text = clean(content)
        if not text or text.startswith("[Cronjob") or text.startswith("[System"):
            continue
        if last.get(sid) == text:  # Hermes 重试会把同一句存好几遍
            continue
        last[sid] = text
        inst = db.rsplit("/state.db", 1)[0].split("/profiles/")[0]
        agent = prof or (db.split("/profiles/")[1].split("/")[0] if "/profiles/" in db else "default")
        label = f"{inst} · {agent}" + (f" · {title}" if title else "")
        items.append({"tool": "hermes", "ts": datetime.fromtimestamp(float(ts), SH), "session": label, "sid": sid, "text": text})
    return items


def sh_quote(s: str) -> str:
    return "'" + s.replace("'", "'\"'\"'") + "'"


def iso(ts: str) -> datetime:
    return datetime.fromisoformat(ts.replace("Z", "+00:00")).astimezone(SH)


# ---------- 输出 ----------
def render(day: str, items: list[dict]) -> str:
    tz = datetime.now(SH).strftime("%Z") or str(SH)
    lines = [f"# 发给 AI agent 的话 · {day}", "", f"来源：Claude Code / Codex / Hermes；只收用户自己的输入，时区 {tz}", ""]
    by_tool = defaultdict(list)
    for it in items:
        by_tool[it["tool"]].append(it)
    for tool in ("claude", "codex", "hermes"):
        if not by_tool.get(tool):
            continue
        lines += [f"## {TOOL_NAME[tool]}（{len(by_tool[tool])} 条）", ""]
        sessions = defaultdict(list)
        for it in by_tool[tool]:
            sessions[(it["sid"], it["session"])].append(it)
        for (_, label), rows in sorted(sessions.items(), key=lambda kv: kv[1][0]["ts"]):
            lines += [f"### {rows[0]['ts'].strftime('%H:%M')} {label}", ""]
            for it in rows:
                body = it["text"].replace("\n", "\n  ")
                lines.append(f"- **{it['ts'].strftime('%H:%M')}** {body}")
            lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def main() -> int:
    global CODEX_HOME, HERMES_HOST, HERMES_DIRS
    ap = argparse.ArgumentParser(description="把你发给 AI agent 的话按天导出成 Markdown")
    ap.add_argument("--out", required=True, help="输出目录，一般是知识库的 raw/agents")
    ap.add_argument("--since", help="起始日期 YYYY-MM-DD，默认 3 天前")
    ap.add_argument("--tz", help="时区，如 Asia/Shanghai；默认本机时区")
    ap.add_argument("--claude-dir", action="append", default=[], help="另外的 Claude Code projects 目录（可重复）")
    ap.add_argument("--codex-dir", help="Codex 数据目录，默认 ~/.codex")
    ap.add_argument("--no-claude", action="store_true")
    ap.add_argument("--no-codex", action="store_true")
    ap.add_argument("--hermes-ssh", help="可选：跑 Hermes 的机器（ssh 主机名）")
    ap.add_argument("--hermes-db", action="append", default=[], help="Hermes 数据目录（含 state.db），可重复")
    args = ap.parse_args()
    set_tz(args.tz)
    CLAUDE_ROOTS.extend(str(Path(d).expanduser()) for d in args.claude_dir)
    if args.codex_dir:
        CODEX_HOME = Path(args.codex_dir).expanduser()
    HERMES_HOST, HERMES_DIRS = args.hermes_ssh or "", args.hermes_db
    OUT = Path(args.out).expanduser()
    STATE = OUT / "state.json"
    start = datetime.strptime(args.since, "%Y-%m-%d").replace(tzinfo=SH) if args.since else \
        datetime.now(SH).replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(days=3)
    since = start.timestamp()
    items = ([] if args.no_claude else claude_items(since)) + ([] if args.no_codex else codex_items(since)) + hermes_items(since)
    seen, days = set(), defaultdict(list)
    for it in sorted(items, key=lambda x: x["ts"]):
        if it["ts"] < start:
            continue
        key = hashlib.sha1(f"{it['tool']}|{it['ts'].strftime('%Y%m%d%H%M%S')}|{it['text']}".encode()).hexdigest()
        if key in seen:  # 续接的会话会把前面的话再存一遍
            continue
        seen.add(key)
        days[it["ts"].strftime("%Y-%m-%d")].append(it)
    OUT.mkdir(parents=True, exist_ok=True)
    state = json.loads(STATE.read_text()) if STATE.exists() else {}
    for day, rows in sorted(days.items()):
        f = OUT / f"{day}.md"
        old = state.get(day, 0)
        if f.exists() and len(rows) < old:
            print(f"{day}：这次只读到 {len(rows)} 条，少于已导出的 {old} 条（原件可能被清理了），保留旧文件")
            continue
        f.write_text(render(day, rows), encoding="utf-8")
        state[day] = len(rows)
        count = defaultdict(int)
        for it in rows:
            count[it["tool"]] += 1
        print(f"{day}：{len(rows)} 条（" + "，".join(f"{TOOL_NAME[k]} {v}" for k, v in count.items()) + "）")
    STATE.write_text(json.dumps(state, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
