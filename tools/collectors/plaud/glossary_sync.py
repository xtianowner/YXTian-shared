#!/usr/bin/env python3
"""把知识库里的语音词条表同步到各语音设备的自定义词库。

词条目录只有一处：知识库里的一页（默认 concepts/voice-glossary.md），表格第一列是词条。
用途：人名、项目名、工具名被语音转写写错时，补进词条表，各设备一起认得。
  Plaud    直接写进账号「自定义术语」（POST /user/me/settings 的 words，逗号分隔）。只增不删：
           Plaud 里有、词条表里没有的词保留，并打印出来提醒补进词条表。
  Typeless 没有公开接口，在 Typeless「词典 → 批量导入」里选 terms.csv（一行一个词，不带表头）。
  其它设备 同一份文件 <知识库>/raw/glossary/terms.txt。

用法：
  WIKI_DIR=~/my-wiki python3 glossary_sync.py            # 同步
  WIKI_DIR=~/my-wiki python3 glossary_sync.py --dry-run  # 只看会加哪些词，不写 Plaud
  GLOSSARY_PAGE 可改词条页的相对路径。
"""
from __future__ import annotations

import argparse
import os
import re
import sys
from pathlib import Path

import plaud_export as pe

WIKI = Path(os.environ.get("WIKI_DIR", ".")).expanduser()
PAGE = WIKI / os.environ.get("GLOSSARY_PAGE", "concepts/voice-glossary.md")
OUT = WIKI / "raw" / "glossary" / "terms.txt"


def terms() -> list[str]:
    out: list[str] = []
    for line in PAGE.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^\|\s*([^|]+?)\s*\|", line)
        if not m or m.group(1) in ("词条", "") or set(m.group(1)) <= set("-: "):
            continue
        if m.group(1) not in out:
            out.append(m.group(1))
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    want = terms()
    if not want:
        raise SystemExit(f"词条表是空的：{PAGE}")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(want) + "\n", encoding="utf-8")
    OUT.with_suffix(".csv").write_text("\n".join(want) + "\n", encoding="utf-8")  # Typeless 批量导入只收 CSV：一行一个词，不带表头
    print(f"词条表 {len(want)} 个 → {OUT}（Typeless 和其它设备导入这个文件）")

    try:
        client = pe.PlaudClient.from_settings()
    except pe.PlaudError as e:
        raise SystemExit(f"词条文件已写好；没连 Plaud：{e}")
    cur = client._request("GET", "/user/me/settings")["data"]
    have = [w.strip() for w in (cur.get("words") or "").split(",") if w.strip()]
    low = {w.lower() for w in have}
    add = [w for w in want if w.lower() not in low]
    extra = [w for w in have if w.lower() not in {x.lower() for x in want}]
    print(f"Plaud 现有 {len(have)} 个，要加 {len(add)} 个：{'、'.join(add) or '无'}")
    if extra:
        print(f"Plaud 里有、词条表里没有（保留，建议补进词条表）：{'、'.join(extra)}")
    if add and not args.dry_run:
        body = {"is_correct": cur.get("is_correct", True), "industry": cur.get("industry"), "words": ",".join(have + add)}
        r = client._request("POST", "/user/me/settings", body=body)
        if r.get("status") != 0:
            raise SystemExit(f"Plaud 没接受：{str(r)[:300]}")
        back = client._request("GET", "/user/me/settings")["data"].get("words") or ""
        n = len([w for w in back.split(",") if w.strip()])
        print(f"已写入，Plaud 现在 {n} 个" + ("" if n == len(have) + len(add) else "（比预期少，可能有数量上限，去网页核对）"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
