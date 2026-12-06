#!/usr/bin/env python3
"""提交前的隐私扫描：扫本仓全部被 git 跟踪（或将要提交）的文本文件，命中就列出来，退出码 1。

模式有三处来源：
1. 内置的通用模式：IPv4 地址、常见密钥形态（sk-、ghp_、AKIA、-----BEGIN）、/Users/<名字>、/home/<名字>。
2. 本机私有词表 tools/private-patterns.local.txt（已 gitignore，不会公开）：一行一个正则，写你自己的
   名字、公司、项目代号、内网网段等。私有词表本身不能进公开仓库，所以只放在本机。
   以 ! 开头的行是放行词：比如你公开用的署名，从人名里排除。
3. 可选 --wiki <你的私有知识库>：读它 entities/people/ 下每页 title 里的中文人名，一起扫。

用法：
  python3 tools/scan_private.py                         # 扫整个仓库
  python3 tools/scan_private.py --wiki ~/my-private-wiki
  python3 tools/scan_private.py --all                   # 连未跟踪的文件也扫
"""
from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOCAL = Path(__file__).resolve().parent / "private-patterns.local.txt"
BUILTIN = [
    r"\b(?!127\.0\.0\.1\b)(?!0\.0\.0\.0\b)(?:\d{1,3}\.){3}\d{1,3}\b",
    r"\bsk-[A-Za-z0-9_-]{16,}",
    r"\bghp_[A-Za-z0-9]{20,}",
    r"\bAKIA[0-9A-Z]{16}\b",
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----",
    r"/Users/(?!you\b|<)[A-Za-z0-9._-]+",
    r"/home/(?!you\b|<)[A-Za-z0-9._-]+",
]
SKIP_DIRS = {".git", "__pycache__", "exports", "reviews"}


def people_names(wiki: Path) -> list[str]:
    names: set[str] = set()
    for f in (wiki / "entities" / "people").glob("*.md"):
        if f.name.startswith("_"):
            continue
        m = re.search(r"^title:\s*(.+)$", f.read_text(encoding="utf-8"), re.M)
        if not m:
            continue
        for tok in re.split(r"[（）()、，,·\s:：/]+", m.group(1)):
            if re.fullmatch(r"[一-鿿]{2,4}", tok) and not tok.endswith(("本人", "模板", "朋友", "同学")):
                names.add(tok)
    return sorted(names)


def files(all_files: bool) -> list[Path]:
    if not all_files:
        r = subprocess.run(["git", "-C", str(ROOT), "ls-files", "-co", "--exclude-standard"],
                           capture_output=True, text=True)
        if r.returncode == 0:
            return [ROOT / p for p in r.stdout.splitlines()]
    out = []
    for dp, dns, fns in os.walk(ROOT):
        dns[:] = [d for d in dns if d not in SKIP_DIRS]
        out += [Path(dp) / f for f in fns]
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description="提交前的隐私扫描")
    ap.add_argument("--wiki", default=os.environ.get("PRIVATE_WIKI", ""), help="私有知识库目录（读人名）")
    ap.add_argument("--all", action="store_true", help="连 git 忽略的文件也扫")
    args = ap.parse_args()
    pats = list(BUILTIN)
    allow: set[str] = set()
    if LOCAL.exists():
        for l in LOCAL.read_text(encoding="utf-8").splitlines():
            l = l.strip()
            if not l or l.startswith("#"):
                continue
            if l.startswith("!"):
                allow.add(l[1:])
            else:
                pats.append(l)
    if args.wiki:
        pats += [re.escape(n) for n in people_names(Path(args.wiki).expanduser()) if n not in allow]
    rx = [(p, re.compile(p)) for p in pats]
    hits = 0
    for f in files(args.all):
        if not f.is_file() or f.resolve() == LOCAL.resolve() or f.suffix in {".png", ".jpg", ".jpeg", ".gif", ".webp", ".pdf", ".mp3"}:
            continue
        try:
            text = f.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        for n, line in enumerate(text.splitlines(), 1):
            for p, r in rx:
                m = r.search(line)
                if m:
                    hits += 1
                    print(f"{f.relative_to(ROOT)}:{n}: 命中 {p!r} → {m.group(0)!r}")
    print(f"扫了 {len(pats)} 个模式；{'没有命中' if not hits else f'{hits} 处命中，不要提交'}")
    return 1 if hits else 0


if __name__ == "__main__":
    sys.exit(main())
