#!/usr/bin/env python3
"""回顾稿试听点校准：让回顾稿里写的时间点正好落在那句话上，并真的听一遍确认。

用法：python3 review_refs.py <回顾稿 key，如 2026-12-02> [--write] [--no-listen]

回顾稿里每个试听点（discuss[].refs[]、speakers[]）写上 "quote"：要让你听到的那句原文（转写里的原字，十来个字即可）。
回顾稿放在 REVIEWS_DIR（默认本目录 reviews/），格式见 README。
依赖：ffmpeg、mlx-whisper（Apple 芯片；其它机器把 listen() 换成任意带逐字时间戳的 Whisper 实现）。
两步定位：
1. 在 Plaud 转写里找到这句话所在的段落（Plaud 只给段落的起止时间，一段最长有几分钟）；
2. 把那段音频切出来，用本机 Whisper 重新识别出逐字时间，找到这句话真正开始的那一秒，写回 "at"，
   同时写 "heard"：那一秒起实际听到的话，供核对。
没写 quote 的试听点标 ✗（必须写）。找不到的也标 ✗，退出码 1。
"""
from __future__ import annotations

import difflib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import plaud_export as pe

REVIEWS = Path(__import__("os").environ.get("REVIEWS_DIR", Path(__file__).parent / "reviews")).expanduser()


def _segments(node):
    if isinstance(node, list) and node and isinstance(node[0], dict) and "start_time" in node[0]:
        return node
    children = node.values() if isinstance(node, dict) else node if isinstance(node, list) else []
    for child in children:
        found = _segments(child)
        if found:
            return found
    return None


def _load(rec_prefix: str, cache: dict) -> list[dict]:
    if rec_prefix not in cache:
        recs = pe.load_index().get("recordings", {})
        rid = next((k for k in recs if k.startswith(rec_prefix)), None)
        raw = pe.EXPORT_DIR / recs[rid]["folder"] / "raw.json" if rid else None
        cache[rec_prefix] = _segments(json.loads(raw.read_text("utf-8"))) if raw and raw.exists() else []
    return cache[rec_prefix]


def _sec(at: str) -> int:
    parts = [int(x) for x in str(at).split(":")]
    while len(parts) < 3:
        parts.insert(0, 0)
    return parts[0] * 3600 + parts[1] * 60 + parts[2]


def _fmt(sec: float) -> str:
    sec = int(sec)
    h, m, s = sec // 3600, sec % 3600 // 60, sec % 60
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def _norm(text: str) -> str:
    return "".join(ch for ch in text if ch.isalnum())


def locate(segs: list[dict], quote: str) -> tuple[float, dict] | None:
    want = _norm(quote)
    for seg in segs:
        body = _norm(seg.get("content", ""))
        pos = body.find(want) if want else -1
        if pos >= 0:
            start, end = int(seg["start_time"]) / 1000, int(seg["end_time"]) / 1000
            return start + (end - start) * pos / max(len(body), 1), seg
    return None


MODEL = "mlx-community/whisper-large-v3-turbo"
PAD = 4.0          # 段落前后各多切几秒，防 Plaud 段落边界不准
MAX_WINDOW = 150   # 段落太长时只听估算位置前后这么多秒


def _audio_path(rec_prefix: str) -> Path | None:
    recs = pe.load_index().get("recordings", {})
    rid = next((k for k in recs if k.startswith(rec_prefix)), None)
    path = pe.EXPORT_DIR / recs[rid]["folder"] / "audio.mp3" if rid else None
    return path if path and path.exists() else None


def listen(rec_prefix: str, seg: dict, estimate: float, quote: str, pad: float = PAD) -> tuple[float, str, float] | None:
    """切出这段音频重新识别，返回（这句话开始的秒数，从那里起听到的话，相似度）。"""
    audio = _audio_path(rec_prefix)
    if not audio:
        return None
    import mlx_whisper  # pip install mlx-whisper

    start, end = int(seg["start_time"]) / 1000 - pad, int(seg["end_time"]) / 1000 + pad
    if end - start > MAX_WINDOW:
        start, end = max(start, estimate - MAX_WINDOW / 2), min(end, estimate + MAX_WINDOW / 2)
    start = max(0.0, start)
    with tempfile.NamedTemporaryFile(suffix=".wav") as tmp:
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{start:.2f}", "-t", f"{end - start:.2f}",
                        "-i", str(audio), "-ar", "16000", "-ac", "1", tmp.name], check=True)
        result = mlx_whisper.transcribe(tmp.name, path_or_hf_repo=MODEL, language="zh", word_timestamps=True,
                                        condition_on_previous_text=False, verbose=None)
    chars: list[tuple[str, float]] = []
    for part in result.get("segments", []):
        for word in part.get("words", []):
            text = _norm(word["word"])
            for i, ch in enumerate(text):
                chars.append((ch, word["start"] + (word["end"] - word["start"]) * i / max(len(text), 1)))
    heard_all, want = "".join(c for c, _ in chars), _norm(quote)
    if not heard_all or not want:
        return None
    match = difflib.SequenceMatcher(None, heard_all, want, autojunk=False)
    blocks = [b for b in match.get_matching_blocks() if b.size]
    if not blocks:
        return None
    # 取匹配最密的一段：以最长公共块为锚，按它在 quote 里的偏移回推这句话的起点
    anchor = max(blocks, key=lambda b: b.size)
    begin = max(0, anchor.a - anchor.b)
    window = heard_all[begin:begin + len(want)]
    ratio = difflib.SequenceMatcher(None, window, want, autojunk=False).ratio()
    return start + chars[begin][1], heard_all[begin:begin + 40], ratio


def landing(segs: list[dict], sec: float) -> dict | None:
    return next((s for s in segs if int(s["start_time"]) / 1000 <= sec + 1 and int(s["end_time"]) / 1000 > sec), None)


def main() -> int:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args or "--help" in sys.argv or "-h" in sys.argv:
        print(__doc__)
        return 2
    path = REVIEWS / f"{args[0]}.json"
    review = json.loads(path.read_text("utf-8"))
    refs = [(c.get("id"), r) for c in review.get("discuss", []) for r in c.get("refs", [])]
    refs += [(s.get("id"), s) for s in review.get("speakers", []) if s.get("rec")]
    cache: dict = {}
    bad = 0
    for owner, ref in refs:
        segs = _load(ref["rec"], cache)
        if ref.get("quote"):
            hit = locate(segs, ref["quote"])
            if not hit:
                bad += 1
                print(f"✗ {owner} {ref['rec']} 没找到：{ref['quote']}")
                continue
            sec, seg = hit
            note = "（按段落位置估算，没听）"
            if "--no-listen" not in sys.argv:
                got = listen(ref["rec"], seg, sec, ref["quote"])
                if not got or got[2] < 0.5:  # 短句或嘈杂：多带些前后文再听一次
                    got = listen(ref["rec"], seg, sec, ref["quote"], pad=20.0)
                if got and got[2] >= 0.5:
                    sec, ref["heard"], note = got[0], got[1], f"听到：{got[1]}（相似 {got[2]:.0%}）"
                else:
                    bad += 1
                    note = f"✗ 重听没对上：{got[1] if got else '没识别出内容'}"
            ref["at"] = _fmt(sec)
            print(f"{'✗' if note.startswith('✗') else '✓'} {owner} {ref['rec']} {ref['at']}  {seg['speaker']}：{ref['quote']}  {note}")
        else:
            bad += 1
            seg = landing(segs, _sec(ref.get("at", "0")))
            print(f"✗ {owner} {ref['rec']} {ref.get('at')} 没写 quote；现在落在：{(seg or {}).get('speaker', '无人说话')}：{(seg or {}).get('content', '')[:50]}")
    if "--write" in sys.argv:
        path.write_text(json.dumps(review, ensure_ascii=False, indent=1) + "\n", "utf-8")
        print(f"已写回 {path.name}")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
