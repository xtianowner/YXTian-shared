#!/usr/bin/env python3
"""把你的飞书知识库接进知识库：目录全收，文档正文按空间决定收不收。

只读：用飞书官方命令行 lark-cli 的 wiki nodes list 和 docs +fetch，不调任何写接口。
空间名单在配置文件里（照 feishu_wiki_spaces.example.json 写）：
- content=true 的空间：docx 正文导成 Markdown，<知识库>/raw/feishu-wiki/<空间>/<路径>.md（按最后编辑时间增量）
- content=false 的空间（比如公司的）：只收目录和链接，正文留在飞书
- 两种都写进知识库的 concepts/feishu-kb-index.md（整页重写）

用法：python3 feishu_wiki_export.py --wiki ~/my-wiki [--config feishu_wiki_spaces.json] [--full]
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
SH = datetime.now().astimezone().tzinfo
PROFILE = "default"
HOST = ""
SPACES: list[dict] = []
KIND = {"docx": "文档", "sheet": "表格", "bitable": "多维表格", "file": "文件", "mindnote": "思维笔记", "slides": "幻灯片"}


def cli(*args: str) -> dict:
    r = subprocess.run(["lark-cli", "--profile", PROFILE, *args], capture_output=True, text=True, cwd=str(Path.home()))
    try:
        d = json.loads(r.stdout)
    except json.JSONDecodeError:
        raise SystemExit(f"lark-cli 输出不是 JSON：{r.stdout[:200]} {r.stderr[:200]}")
    return d


def walk(space: str, parent: str | None = None, path: tuple = ()) -> list[dict]:
    params = {"space_id": space, "page_size": 50}
    if parent:
        params["parent_node_token"] = parent
    d = cli("wiki", "nodes", "list", "--params", json.dumps(params), "--page-all")
    if not d.get("ok", True) and "data" not in d:
        raise SystemExit(f"读目录失败：{json.dumps(d, ensure_ascii=False)[:300]}")
    out = []
    for n in d.get("data", {}).get("items") or []:
        n["path"] = path + (n["title"].strip(),)
        out.append(n)
        if n.get("has_child"):
            out += walk(space, n["node_token"], n["path"])
    return out


def slug(s: str) -> str:
    return re.sub(r'[\\/:*?"<>|\s]+', "_", s).strip("_") or "untitled"


def day(ts) -> str:
    return datetime.fromtimestamp(int(ts), SH).strftime("%Y-%m-%d") if ts else ""


def main() -> None:
    global PROFILE, HOST, SPACES
    ap = argparse.ArgumentParser(description="把飞书知识库的目录和正文接进知识库")
    ap.add_argument("--wiki", required=True, help="知识库目录")
    ap.add_argument("--config", default=str(HERE / "feishu_wiki_spaces.json"), help="空间名单配置")
    ap.add_argument("--full", action="store_true", help="不看上次的编辑时间，正文全部重导")
    a = ap.parse_args()
    cfg = json.loads(Path(a.config).expanduser().read_text(encoding="utf-8"))
    PROFILE, HOST, SPACES = cfg.get("profile", "default"), cfg["host"].rstrip("/") + "/wiki/", cfg["spaces"]
    OUT = Path(a.wiki).expanduser() / "raw" / "feishu-wiki"
    STATE = OUT / "state.json"
    OUT.mkdir(parents=True, exist_ok=True)
    state = {} if a.full or not STATE.exists() else json.loads(STATE.read_text(encoding="utf-8"))
    today = datetime.now(SH).strftime("%Y-%m-%d")
    L = ["---", "title: 飞书知识库目录", "type: concept", f"created: {today}", f"updated: {today}", "tags: []",
         "sources: []", "generated_by: feishu_wiki_export.py", "---", "# 飞书知识库目录", "",
         "> 本页是飞书知识库的目录，脚本生成，不手改。",
         "> 标「正文已收」的，Markdown 副本在 `raw/feishu-wiki/<空间>/`，全库搜索能搜到；以飞书上的为准，副本只为了让 AI 读得到。", ""]
    fetched = 0
    for sp in SPACES:
        nodes = walk(sp["id"])
        L += [f"## {sp['name']}", "", (sp.get("note", "") + "。" if sp.get("note") else "") + f"共 {len(nodes)} 页。", ""]
        for n in nodes:
            kind, edited = n.get("obj_type", ""), n.get("obj_edit_time")
            mark = ""
            if sp["content"] and kind == "docx":
                f = OUT / slug(sp["name"]) / Path(*[slug(p) for p in n["path"]]).with_suffix(".md")
                if state.get(n["node_token"]) != edited or not f.exists():
                    d = cli("docs", "+fetch", "--doc", n["obj_token"], "--doc-format", "markdown")
                    body = (d.get("data", {}).get("document") or {}).get("content")
                    if body is None:
                        print(f"没读到正文：{' / '.join(n['path'])}：{json.dumps(d.get('error'), ensure_ascii=False)[:160]}")
                    else:
                        f.parent.mkdir(parents=True, exist_ok=True)
                        f.write_text(f"<!-- 飞书原文：{HOST}{n['node_token']} ｜最后编辑 {day(edited)} -->\n\n{body.rstrip()}\n", encoding="utf-8")
                        state[n["node_token"]] = edited
                        fetched += 1
                if f.exists():
                    mark = "，正文已收"
            L.append("{}- [{}]({}{}) — {}，{} 改{}".format("  " * (len(n["path"]) - 1), n["title"].strip().replace("[", "（").replace("]", "）"),
                                                        HOST, n["node_token"], KIND.get(kind, kind), day(edited), mark))
        L.append("")
    STATE.write_text(json.dumps(state, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (Path(a.wiki).expanduser() / "concepts" / "feishu-kb-index.md").write_text("\n".join(L), encoding="utf-8")
    print(f"目录已写；本次导出正文 {fetched} 篇")


if __name__ == "__main__":
    main()
