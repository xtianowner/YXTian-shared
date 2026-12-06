#!/usr/bin/env python3
"""把你点过名的飞书聊天导成按天的 Markdown，作为知识库的原始材料（raw/feishu/）。

只导名单文件（默认本目录 feishu_sources.json，照 feishu_sources.example.json 写）里列出的聊天；
没列进去的人和群一律不读、不导。加新聊天：先用
`lark-cli --profile <账号> im +chat-list --types=p2p,group` 只看名字，确认后把 chat_id 加进名单。
依赖飞书官方命令行 lark-cli，并已用 `lark-cli --profile <名字>` 登录。

输出：<--out>/<聊天名>/<YYYY-MM-DD>.md，增量：每次从上次最后一条之后接着导。
时间按 --tz（默认环境变量 TZ 或本机时区；lark-cli 按进程时区显示时间）。

用法：
  python3 feishu_export.py --out ~/my-wiki/raw/feishu            # 增量导出
  python3 feishu_export.py --out ~/my-wiki/raw/feishu --full     # 从头重导
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
TZ_NAME = ""


def fetch(profile: str, chat_id: str, start: str | None) -> list[dict]:
    cmd = ["lark-cli", "--profile", profile, "im", "+chat-messages-list", "--chat-id", chat_id,
           "--order", "asc", "--page-all", "--page-limit", "1000", "--no-reactions", "--json"]
    if start:
        cmd += ["--start", start]
    env = {**os.environ, **({"TZ": TZ_NAME} if TZ_NAME else {})}
    r = subprocess.run(cmd, capture_output=True, text=True, env=env)
    text = r.stdout[r.stdout.find("{"):] if "{" in r.stdout else ""
    if r.returncode or not text:
        raise SystemExit(f"拉取失败 {chat_id}：{(r.stderr or r.stdout)[-400:]}")
    data = json.loads(text)
    if not data.get("ok", True):
        raise SystemExit(f"拉取失败 {chat_id}：{data.get('error')}")
    return data["data"].get("messages") or []


def render(m: dict) -> str:
    who = (m.get("sender") or {}).get("name") or ("系统" if m.get("msg_type") == "system" else "？")
    content = m.get("content")
    if not isinstance(content, str):
        content = json.dumps(content, ensure_ascii=False)
    content = content.strip().replace("\n", "\n  ")
    kind = "" if m.get("msg_type") in ("text", "post", "system", None) else f"〔{m['msg_type']}〕"
    return f"- **{m['create_time'][11:16]} {who}**：{kind}{content}"


def slug(name: str) -> str:
    return re.sub(r'[\\/:*?"<>|\s]+', "_", name).strip("_") or "chat"


def main() -> int:
    global TZ_NAME
    ap = argparse.ArgumentParser(description="把名单里的飞书聊天按天导出成 Markdown")
    ap.add_argument("--out", required=True, help="输出目录，一般是知识库的 raw/feishu")
    ap.add_argument("--sources", default=str(HERE / "feishu_sources.json"), help="名单文件")
    ap.add_argument("--tz", default=os.environ.get("TZ", ""), help="时区，如 Asia/Shanghai")
    ap.add_argument("--full", action="store_true")
    args = ap.parse_args()
    TZ_NAME = args.tz
    OUT = Path(args.out).expanduser()
    STATE = OUT / "state.json"
    sources = json.loads(Path(args.sources).expanduser().read_text(encoding="utf-8"))["chats"]
    OUT.mkdir(parents=True, exist_ok=True)
    state = {} if args.full or not STATE.exists() else json.loads(STATE.read_text(encoding="utf-8"))
    for src in sources:
        key = src["chat_id"]
        last = state.get(key, {})
        msgs = fetch(src["profile"], key, last.get("last_time"))
        seen = set(last.get("last_ids", []))
        msgs = [m for m in msgs if m["message_id"] not in seen and not m.get("deleted")]
        if not msgs:
            print(f"{src['name']}：没有新消息")
            continue
        days = defaultdict(list)
        for m in msgs:
            days[m["create_time"][:10]].append(m)
        folder = OUT / slug(src["name"])
        folder.mkdir(exist_ok=True)
        for day, items in sorted(days.items()):
            f = folder / f"{day}.md"
            head = "" if f.exists() and not args.full else f"# {src['name']} · {day}\n\n来源：飞书（{src.get('account', src['profile'])}）{src.get('kind', '')}\n\n"
            mode = "w" if args.full or not f.exists() else "a"
            with f.open(mode, encoding="utf-8") as fh:
                fh.write(head + "\n".join(render(m) for m in items) + "\n")
        last_time = msgs[-1]["create_time"]
        state[key] = {"name": src["name"], "last_time": last_time,
                      "last_ids": [m["message_id"] for m in msgs if m["create_time"] == last_time]}
        print(f"{src['name']}：新增 {len(msgs)} 条，{len(days)} 天（{min(days)} – {max(days)}）")
    STATE.write_text(json.dumps(state, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
