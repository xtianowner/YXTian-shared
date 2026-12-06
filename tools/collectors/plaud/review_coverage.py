#!/usr/bin/env python3
"""回顾稿覆盖检查：当天每条录音里「有人在说话」的时段，回顾稿有没有交代。

用法：python3 review_coverage.py <key>     例：python3 review_coverage.py 2026-12-03

把每条录音按 15 分钟切格，一格里转写超过 1200 字算「有内容」。一格算已交代，需满足其一：
  - 回顾稿里有落在这一格的试听点（discuss[].refs、speakers）；
  - 回顾稿 covered[] 里声明了这一段（写明是什么、放在哪张卡，或为什么跳过）：
      {"rec": "606f5535", "from": "3:42", "to": "4:54", "what": "开发周会", "card": "d6"}
      {"rec": "609238c8", "from": "0:24", "to": "0:39", "what": "地铁报站", "skip": true}
有没交代的时段就列出来并返回 1。用途：防止一场长会被压成几行、整段漏掉。
"""
import json
import sys

import plaud_export as pe
from review_refs import REVIEWS, _fmt, _load, _sec

BUCKET, DENSE = 15 * 60, 1200


def main() -> int:
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
        print(__doc__)
        return 2
    key = sys.argv[1]
    review = json.loads((REVIEWS / f"{key}.json").read_text(encoding="utf-8"))
    rng = review.get("range")
    if not (isinstance(rng, list) and len(rng) == 2 and all(isinstance(d, str) and len(d) == 10 for d in rng)):
        print(f"✗ range 必须是 [起, 止] 两个日期（单日也写两遍），现在是 {rng!r}；面板读不到第二项会整页空白")
        return 1
    days = set(rng)
    recs = [r for r in pe.load_state().get("records", {}).values()] if hasattr(pe, "load_state") else []
    marks: dict[str, list[tuple[int, int]]] = {}
    for card in review.get("discuss", []):
        for ref in card.get("refs", []):
            marks.setdefault(ref["rec"], []).append((_sec(ref["at"]), _sec(ref["at"])))
    for sp in review.get("speakers", []):
        marks.setdefault(sp["rec"], []).append((_sec(sp["at"]), _sec(sp["at"])))
    for cov in review.get("covered", []):
        marks.setdefault(cov["rec"], []).append((_sec(cov["from"]), _sec(cov["to"])))
    folders = sorted(p for p in pe.EXPORT_DIR.iterdir() if p.is_dir() and p.name[:10] in days)
    cache, missing = {}, 0
    for folder in folders:
        rec = folder.name.rsplit("_", 1)[-1]
        segs = _load(rec, cache)
        if not segs:
            continue
        chars: dict[int, int] = {}
        for seg in segs:
            chars[int(seg["start_time"] / 1000) // BUCKET] = chars.get(int(seg["start_time"] / 1000) // BUCKET, 0) + len(seg.get("content") or "")
        gaps = []
        for bucket in sorted(chars):
            lo, hi = bucket * BUCKET, (bucket + 1) * BUCKET
            if chars[bucket] < DENSE or any(a < hi and b >= lo for a, b in marks.get(rec, [])):
                continue
            if gaps and gaps[-1][1] == lo:
                gaps[-1][1], gaps[-1][2] = hi, gaps[-1][2] + chars[bucket]
            else:
                gaps.append([lo, hi, chars[bucket]])
        title = folder.name[11:15] + " " + rec
        if not gaps:
            print(f"✓ {title}  都交代了")
        for lo, hi, n in gaps:
            missing += 1
            print(f"✗ {title}  {_fmt(lo)}–{_fmt(hi)}  约 {n} 字没有交代")
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
