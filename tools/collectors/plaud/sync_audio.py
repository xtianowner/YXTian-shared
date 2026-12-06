#!/usr/bin/env python3
"""可选：把已导出的录音音频同步进一个单独的私有 git 仓库（建议开 Git LFS）。

音频太大，不适合放进每台机器都要克隆的知识库，所以单放一个仓库。
每条录音一个文件夹，名字和知识库 raw/plaud/ 下的一致，方便音频和原文对上：
  <AUDIO_REPO>/<YYYYMMDD-HHMM-ID前8位>/audio.mp3 + meta.json
音频用硬链接放进仓库目录，不多占磁盘。

用法：
  python3 sync_audio.py            # 同步并提交推送
  python3 sync_audio.py --dry-run  # 只列出会新增哪些
环境变量：AUDIO_REPO（音频仓的本地克隆，必填）、WIKI_DIR（知识库目录，必填）
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

import plaud_export as pe

AUDIO_REPO = Path(os.environ.get("AUDIO_REPO", "")).expanduser()
WIKI_RAW = Path(os.environ.get("WIKI_DIR", "")).expanduser() / "raw" / "plaud"


def folder_for(rec: dict, wiki_names: list[str]) -> str:
    """和 wiki raw/plaud 的文件夹同名；wiki 里没有就按 日期-时间-ID前8位 起名。"""
    stamp = rec["startTime"][:16].replace("-", "").replace("T", "-").replace(":", "")  # 20261201-1008
    id8 = rec["id"][:8]
    by_id = [n for n in wiki_names if n.endswith(id8)]
    if by_id:
        return by_id[0]
    same_time = [n for n in wiki_names if n.startswith(stamp)]
    if len(same_time) == 1:  # 少数手工起名的文件夹
        return same_time[0]
    return f"{stamp}-{id8}"


def git(*args: str) -> str:
    return subprocess.run(["git", "-C", str(AUDIO_REPO), *args], check=True, capture_output=True, text=True).stdout


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    if not os.environ.get("AUDIO_REPO") or not os.environ.get("WIKI_DIR"):
        print("请先设置 AUDIO_REPO（音频仓本地克隆）和 WIKI_DIR（知识库目录）", file=sys.stderr)
        return 1
    if not (AUDIO_REPO / ".git").is_dir():
        print(f"音频仓不存在：{AUDIO_REPO}（先建一个私有仓库并 git clone 到这里）", file=sys.stderr)
        return 1
    wiki_names = sorted(p.name for p in WIKI_RAW.iterdir() if p.is_dir()) if WIKI_RAW.is_dir() else []
    added = []
    for rec in pe.load_index().get("recordings", {}).values():
        src = pe.EXPORT_DIR / rec["folder"] / "audio.mp3"
        if not src.is_file():
            continue
        dest_dir = AUDIO_REPO / folder_for(rec, wiki_names)
        dest = dest_dir / "audio.mp3"
        if dest.exists():
            continue
        added.append(dest_dir.name)
        if args.dry_run:
            continue
        dest_dir.mkdir(parents=True, exist_ok=True)
        try:
            os.link(src, dest)
        except OSError:  # 跨卷时退回复制
            import shutil
            shutil.copy2(src, dest)
        meta = {k: rec.get(k) for k in ("id", "title", "startTime", "durationMs")}
        (dest_dir / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"新增 {len(added)} 条" + ("（预演）" if args.dry_run else ""))
    for name in sorted(added):
        print("  " + name)
    if args.dry_run or not added:
        return 0
    git("add", "-A")
    git("commit", "-q", "-m", f"音频：新增 {len(added)} 条（{min(added)[:8]}–{max(added)[:8]}）")
    print("提交完成，推送中（LFS 上传，量大时较慢）…")
    subprocess.run(["git", "-C", str(AUDIO_REPO), "push", "-q", "origin", "HEAD"], check=True)
    print("已推送到音频仓的 origin")
    return 0


if __name__ == "__main__":
    sys.exit(main())
