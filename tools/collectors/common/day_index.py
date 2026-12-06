#!/usr/bin/env python3
"""生成知识库的按天总索引 concepts/timeline.md：录音、聊天、对 agent 说的话按天对齐，一天一行。

只读知识库的 raw/ 和 sources/，不读原始数据源；每次整页重写，可以随时重跑。
认的原件布局（就是本仓各采集脚本的输出）：
  raw/plaud/<YYYYMMDD-HHMM-…>/           一条录音一个文件夹
  raw/agents/<YYYY-MM-DD>.md             对 agent 说的话（每条以 "- **HH:MM**" 开头）
  raw/<应用>/<会话>/<YYYY-MM-DD>.md       任意聊天应用（飞书、Telegram……），一个应用一列
会话文件夹名以 "_" 开头的不计（放不进每日回顾的，比如广告群）。
回顾页：sources/ 里文件名以 YYYYMMDD 结尾的算那一天；标题写成「YYYY-MM-DD ~ MM-DD …」的算一段。

用法：python3 day_index.py --wiki ~/my-wiki
"""
from __future__ import annotations

import argparse
import re
from collections import defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path

WEEK = "一二三四五六日"
SKIP_PREFIX = "_"
NOT_CHAT = {"plaud", "agents", "assets", "glossary"}


def chats(root: Path) -> dict[str, list[str]]:
    out: dict[str, list[str]] = defaultdict(list)
    for d in sorted(p for p in root.iterdir() if p.is_dir() and not p.name.startswith(SKIP_PREFIX)):
        for f in d.glob("*.md"):
            if re.fullmatch(r"\d{4}-\d{2}-\d{2}", f.stem):
                out[f.stem].append(d.name)
    return out


def reviews(src: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    spans = []
    for f in sorted(src.glob("*.md")) if src.exists() else []:
        m = re.search(r"(\d{4})(\d{2})(\d{2})$", f.stem)
        if m and not re.search(r"week|period", f.stem):
            out["-".join(m.groups())] = f.stem
            continue
        t = re.search(r"^title:\s*(\d{4})-(\d{2})-(\d{2})\s*[~～]\s*(\d{2})-(\d{2})", f.read_text(encoding="utf-8"), re.M)
        if t:
            y, m1, d1, m2, d2 = map(int, t.groups())
            spans.append((date(y, m1, d1), date(y, m2, d2), f.stem))
    for a, b, name in spans:
        d = a
        while d <= b:
            out.setdefault(d.isoformat(), name)
            d += timedelta(days=1)
    return out


def names(xs: list[str], n: int = 30) -> str:
    xs = [x.replace("|", "／") for x in xs]
    return "、".join(xs[:n]) + (f" 等 {len(xs)} 个" if len(xs) > n else "")


def main() -> int:
    ap = argparse.ArgumentParser(description="生成知识库的按天总索引 concepts/timeline.md")
    ap.add_argument("--wiki", required=True, help="知识库目录")
    wiki = Path(ap.parse_args().wiki).expanduser()
    raw = wiki / "raw"
    if not raw.is_dir():
        print(f"没有 {raw}")
        return 1
    plaud: dict[str, int] = defaultdict(int)
    if (raw / "plaud").is_dir():
        for d in (raw / "plaud").iterdir():
            m = re.match(r"(\d{4})(\d{2})(\d{2})-", d.name)
            if m and d.is_dir():
                plaud["-".join(m.groups())] += 1
    agents = {}
    for f in (raw / "agents").glob("*.md") if (raw / "agents").is_dir() else []:
        agents[f.stem] = len(re.findall(r"^- \*\*\d\d:\d\d\*\*", f.read_text(encoding="utf-8"), re.M))
    apps = {p.name: chats(p) for p in sorted(raw.iterdir()) if p.is_dir() and p.name not in NOT_CHAT}
    apps = {k: v for k, v in apps.items() if v}
    rv = reviews(wiki / "sources")
    days = sorted(set(plaud) | set(agents) | {d for v in apps.values() for d in v}, reverse=True)
    if not days:
        print("raw/ 里还没有按天的原件")
        return 0
    today = datetime.now().strftime("%Y-%m-%d")
    L = ["---", "title: 按天总索引", "type: concept", f"created: {today}", f"updated: {today}", "tags: []",
         "sources: []", "generated_by: day_index.py", "---", "# 按天总索引", "",
         "> 一天一行：这一天有哪些原件、回顾写在哪。想知道「某天发生了什么」先看这里，再去读回顾页；回顾页没写到的，回原件找。",
         "> 本页由脚本生成，不手改。", "",
         f"共 {len(days)} 天有记录（{days[-1]} ～ {days[0]}）；其中 {sum(1 for d in days if d in rv)} 天已写回顾。", ""]
    cols = ["录音"] + list(apps) + ["对 agent 说的话", "回顾"]
    month = None
    for d in days:
        if d[:7] != month:
            month = d[:7]
            L += ["", f"## {month}", "", "| 日期 | " + " | ".join(cols) + " |", "|---" * (len(cols) + 1) + "|"]
        w = WEEK[date.fromisoformat(d).weekday()]
        cells = [f"{plaud[d]} 条" if plaud.get(d) else ""] + [names(apps[a].get(d, [])) for a in apps]
        cells += [f"{agents[d]} 条" if agents.get(d) else "",
                  f"[[{rv[d]}]]" if d in rv else ("待整理" if plaud.get(d) or agents.get(d) else "")]
        L.append(f"| {d[5:]} 周{w} | " + " | ".join(cells) + " |")
    (wiki / "concepts").mkdir(exist_ok=True)
    (wiki / "concepts" / "timeline.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"timeline.md：{len(days)} 天，{days[-1]} ～ {days[0]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
