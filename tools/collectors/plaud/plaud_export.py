#!/usr/bin/env python3
"""Plaud 中国区（web.plaud.cn）录音导出。

只调用读取类接口：录音列表、录音详情（转写 + 摘要）、音频临时链接。
令牌从环境变量 PLAUD_TOKEN 或本目录 .env 读取，绝不写入日志或导出文件。
走的是网页版接口 api.plaud.cn（非官方，Plaud 改版可能失效），只读不写。
时区：环境变量 PLAUD_TZ（如 Asia/Shanghai），默认本机时区。

用法：
  python3 plaud_export.py export            # 增量导出全部录音（转写 + 摘要）
  python3 plaud_export.py export --audio    # 同时下载音频
  python3 plaud_export.py export --limit 5  # 只看最新 5 条
  python3 plaud_export.py list              # 只列出录音，不导出
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import random
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable, Iterable, Optional

ROOT = Path(__file__).resolve().parent
EXPORT_DIR = Path(os.environ.get("PLAUD_EXPORT_DIR", ROOT / "exports"))
ENV_FILE = ROOT / ".env"
DEFAULT_API_BASE = "https://api.plaud.cn"
DEFAULT_WEB_ORIGIN = "https://web.plaud.cn"
TZ = __import__("zoneinfo").ZoneInfo(os.environ["PLAUD_TZ"]) if os.environ.get("PLAUD_TZ") else datetime.now().astimezone().tzinfo
PAGE_SIZE = 50
DETAIL_BATCH = 10

Log = Callable[[str], None]


class PlaudError(RuntimeError):
    pass


class AuthError(PlaudError):
    pass


# ---------------------------------------------------------------- config

def load_env_file(path: Path = ENV_FILE) -> dict[str, str]:
    values: dict[str, str] = {}
    try:
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            values[key.strip()] = value.strip().strip('"').strip("'")
    except OSError:
        pass
    return values


def setting(name: str, default: str = "") -> str:
    return os.environ.get(name) or load_env_file().get(name) or default


def normalize_token(raw: str) -> str:
    token = raw.strip()
    if token.lower().startswith("bearer "):
        token = token[7:].strip()
    return token


def save_token(raw: str, path: Path = ENV_FILE) -> None:
    token = normalize_token(raw)
    if not re.fullmatch(r"[A-Za-z0-9._\-]{20,4096}", token):
        raise PlaudError("令牌格式不对：应为浏览器 Authorization 请求头里 bearer 后面那一串")
    values = load_env_file(path)
    values["PLAUD_TOKEN"] = token
    body = "".join(f"{key}={value}\n" for key, value in values.items())
    path.write_text(body, encoding="utf-8")
    os.chmod(path, 0o600)


def _jwt_exp(token: str) -> float:
    try:
        part = token.split(".")[1]
        return float(json.loads(base64.urlsafe_b64decode(part + "=" * (-len(part) % 4))).get("exp", 0))
    except Exception:
        return 0.0


def refresh_token_if_needed(path: Path = ENV_FILE, margin: int = 2 * 3600) -> bool:
    """访问令牌只有一天。.env 里有长期令牌（PLAUD_REFRESH_TOKEN）时，快到期就用 Plaud 网页端同一个接口换新的。

    网页端的登录会话失效后长期令牌也跟着失效（返回 -420），那时只能重新登录 web.plaud.cn。
    """
    values = load_env_file(path)
    token, refresh = values.get("PLAUD_TOKEN", ""), values.get("PLAUD_REFRESH_TOKEN", "")
    workspace = values.get("PLAUD_WORKSPACE_ID", "")
    if not refresh or not workspace or _jwt_exp(token) - time.time() > margin:
        return False
    domain = values.get("PLAUD_API_DOMAIN") or DEFAULT_API_BASE
    request = urllib.request.Request(f"{domain.rstrip('/')}/user-app/auth/workspace/refresh/{workspace}", data=b"{}",
                                     method="POST", headers={"Authorization": f"bearer {refresh}",
                                                             "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except (urllib.error.URLError, ValueError):
        return False
    data = payload.get("data") or {}
    fresh = data.get("workspace_token") or data.get("access_token")
    if payload.get("status") != 0 or not fresh:
        return False
    values["PLAUD_TOKEN"] = fresh
    values["PLAUD_REFRESH_TOKEN"] = data.get("refresh_token") or refresh
    path.write_text("".join(f"{key}={value}\n" for key, value in values.items()), encoding="utf-8")
    os.chmod(path, 0o600)
    return True


# ---------------------------------------------------------------- client

class PlaudClient:
    def __init__(self, token: str, api_base: str = DEFAULT_API_BASE, origin: str = DEFAULT_WEB_ORIGIN):
        if not token:
            raise AuthError("未配置令牌：请在本目录 .env 写入 PLAUD_TOKEN=...（get-token.js 能帮你取），或设环境变量 PLAUD_TOKEN")
        self.token = normalize_token(token)
        self.api_base = api_base.rstrip("/")
        self.origin = origin.rstrip("/")

    @classmethod
    def from_settings(cls) -> "PlaudClient":
        if not os.environ.get("PLAUD_TOKEN"):
            refresh_token_if_needed()
        return cls(
            setting("PLAUD_TOKEN"),
            setting("PLAUD_API_BASE", DEFAULT_API_BASE),
            setting("PLAUD_WEB_ORIGIN", DEFAULT_WEB_ORIGIN),
        )

    def _request(self, method: str, path: str, params: Optional[dict] = None, body: Any = None) -> Any:
        query = dict(params or {})
        query["r"] = random.random()
        url = f"{self.api_base}{path}?{urllib.parse.urlencode(query)}"
        data = json.dumps(body).encode("utf-8") if body is not None else None
        request = urllib.request.Request(url, data=data, method=method, headers={
            "Authorization": f"bearer {self.token}",
            "Content-Type": "application/json",
            "Accept": "application/json, text/plain, */*",
            "Origin": self.origin,
            "Referer": f"{self.origin}/",
            "app-platform": "web",
            "edit-from": "web",
            "User-Agent": ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 "
                           "(KHTML, like Gecko) Version/18.6 Safari/605.1.15"),
        })
        for attempt in range(3):
            try:
                with urllib.request.urlopen(request, timeout=60) as response:
                    payload = json.loads(response.read().decode("utf-8"))
                break
            except urllib.error.HTTPError as error:
                if error.code in (401, 403):
                    raise AuthError("令牌无效或已过期，请到 web.plaud.cn 重新登录后复制新令牌") from None
                if error.code >= 500 and attempt < 2:
                    time.sleep(1 + attempt)
                    continue
                raise PlaudError(f"接口 {path} 返回 HTTP {error.code}") from None
            except urllib.error.URLError as error:
                if attempt < 2:
                    time.sleep(1 + attempt)
                    continue
                raise PlaudError(f"无法连接 {self.api_base}：{error.reason}") from None
        if isinstance(payload, dict):
            status, msg = payload.get("status"), payload.get("msg") or payload.get("message") or ""
            if status == -302 or "region mismatch" in str(msg):
                raise PlaudError("账号区域不匹配：这个令牌不属于 PLAUD_API_BASE 指向的区域")
            if isinstance(status, int) and status < 0 and ("auth" in str(msg).lower() or "token" in str(msg).lower()):
                raise AuthError(f"令牌无效或已过期（{msg}），请到 web.plaud.cn 重新登录后复制新令牌")
            if isinstance(status, int) and status < 0:
                raise PlaudError(f"接口 {path} 返回错误 {status}：{msg}")
        return payload

    def list_files(self, skip: int = 0, limit: int = PAGE_SIZE) -> list[dict]:
        data = self._request("GET", "/file/simple/web", {
            "skip": skip, "limit": limit, "is_trash": 0, "sort_by": "start_time", "is_desc": "true",
        })
        # 注意：data_file_total 只是本页条数，不是总数；以"本页不满"判断到底
        return list(data.get("data_file_list") or [])

    def iter_files(self, limit: Optional[int] = None) -> Iterable[dict]:
        skip, seen = 0, 0
        while True:
            page = self.list_files(skip, PAGE_SIZE)
            for item in page:
                yield item
                seen += 1
                if limit and seen >= limit:
                    return
            skip += len(page)
            if len(page) < PAGE_SIZE:
                return

    def details(self, file_ids: list[str]) -> list[dict]:
        if not file_ids:
            return []
        data = self._request("POST", "/file/list", body=file_ids)
        return list(data.get("data_file_list") or [])

    def audio_url(self, file_id: str) -> str:
        data = self._request("GET", f"/file/temp-url/{file_id}")
        url = data.get("temp_url") or ""
        if not url:
            raise PlaudError("没有拿到音频链接")
        return url


# ---------------------------------------------------------------- rendering

def fmt_ms(ms: Any) -> str:
    try:
        total = int(ms) // 1000
    except (TypeError, ValueError):
        return "00:00"
    hours, rest = divmod(total, 3600)
    minutes, seconds = divmod(rest, 60)
    return f"{hours}:{minutes:02d}:{seconds:02d}" if hours else f"{minutes:02d}:{seconds:02d}"


def start_dt(item: dict) -> Optional[datetime]:
    value = item.get("start_time")
    if isinstance(value, (int, float)) and value > 0:
        return datetime.fromtimestamp(value / 1000, tz=TZ)
    return None


def parse_summary(raw: Any) -> str:
    if not raw:
        return ""
    if not isinstance(raw, str):
        return json.dumps(raw, ensure_ascii=False, indent=2)
    text = raw.strip()
    if not text.startswith("{"):
        return raw
    try:
        parsed = json.loads(text)
    except json.JSONDecodeError:
        return raw
    if isinstance(parsed, dict):
        for candidate in (parsed.get("markdown"), (parsed.get("content") or {}).get("markdown")
                          if isinstance(parsed.get("content"), dict) else None, parsed.get("summary")):
            if isinstance(candidate, str) and candidate.strip():
                return candidate
    return raw


def summary_text(detail: dict) -> str:
    content = parse_summary(detail.get("ai_content"))
    if not content:
        summaries = detail.get("summary_list") or []
        content = parse_summary(summaries[0]) if summaries else ""
    return content


def segments(detail: dict) -> list[dict]:
    return [seg for seg in (detail.get("trans_result") or []) if isinstance(seg, dict)]


def render_transcript(item: dict, detail: dict) -> str:
    title = item.get("filename") or detail.get("filename") or item.get("id")
    when = start_dt(item)
    lines = [f"# {title}", "",
             f"- 时间：{when.strftime('%Y-%m-%d %H:%M') if when else '未知'}",
             f"- 时长：{fmt_ms(item.get('duration'))}",
             f"- Plaud ID：`{item.get('id')}`", "", "## 转写", ""]
    outline = [o for o in (detail.get("outline_result") or []) if isinstance(o, dict) and o.get("topic")]
    if outline:
        lines[-2:-2] = ["## 大纲", "", *[f"- [{fmt_ms(o.get('start_time'))}] {o['topic']}" for o in outline], ""]
    segs = segments(detail)
    if not segs:
        lines.append("（暂无转写）")
    for seg in segs:
        speaker = seg.get("speaker") or "说话人"
        lines.append(f"**[{fmt_ms(seg.get('start_time'))}] {speaker}**：{(seg.get('content') or '').strip()}")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def safe_name(text: str, limit: int = 60) -> str:
    cleaned = re.sub(r"[\\/:*?\"<>|\x00-\x1f]+", "_", text).strip(" ._")
    return (cleaned or "untitled")[:limit]


def folder_name(item: dict) -> str:
    when = start_dt(item)
    prefix = when.strftime("%Y-%m-%d_%H%M") if when else "unknown"
    return f"{prefix}_{safe_name(item.get('filename') or '')}_{str(item.get('id'))[:8]}"


# ---------------------------------------------------------------- export

def load_index() -> dict:
    try:
        return json.loads((EXPORT_DIR / "index.json").read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {"recordings": {}}


def save_index(index: dict) -> None:
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    index["updatedAt"] = datetime.now(TZ).isoformat(timespec="seconds")
    tmp = EXPORT_DIR / "index.json.tmp"
    tmp.write_text(json.dumps(index, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(EXPORT_DIR / "index.json")


def fingerprint(item: dict) -> str:
    return f"{item.get('edit_time') or item.get('version_ms') or ''}|{item.get('is_trans')}|{item.get('is_summary')}"


def download(url: str, target: Path) -> None:
    tmp = target.with_suffix(target.suffix + ".part")
    with urllib.request.urlopen(url, timeout=300) as response, open(tmp, "wb") as handle:
        while chunk := response.read(1 << 16):
            handle.write(chunk)
    tmp.replace(target)


def cloud_list() -> list[dict]:
    """云端全部录音的精简信息，附带本地导出状态。"""
    known = load_index().get("recordings", {})
    result = []
    for item in PlaudClient.from_settings().iter_files():
        when = start_dt(item)
        local = known.get(item["id"])
        result.append({
            "id": item["id"], "title": item.get("filename") or "",
            "startTime": when.isoformat(timespec="minutes") if when else None,
            "durationMs": item.get("duration") or 0,
            "hasTrans": bool(item.get("is_trans")), "hasSummary": bool(item.get("is_summary")),
            "exported": bool(local), "stale": bool(local) and local.get("fingerprint") != fingerprint(item),
            "audio": bool(local and local.get("audio")),
        })
    return result


def export(limit: Optional[int] = None, audio: bool = False, force: bool = False, log: Log = print,
           ids: Optional[list[str]] = None) -> dict:
    client = PlaudClient.from_settings()
    index = load_index()
    known: dict = index.setdefault("recordings", {})
    items = list(client.iter_files(None if ids else limit))
    log(f"云端共列出 {len(items)} 条录音")
    if ids:
        wanted = set(ids)
        items = [item for item in items if item["id"] in wanted]
        force = True
        log(f"按勾选导出 {len(items)} 条")
    pending = [item for item in items if force or known.get(item["id"], {}).get("fingerprint") != fingerprint(item)
               or (audio and not known.get(item["id"], {}).get("audio"))]
    log(f"需要导出 {len(pending)} 条（其余未变化，跳过）")
    done = 0
    for start in range(0, len(pending), DETAIL_BATCH):
        batch = pending[start:start + DETAIL_BATCH]
        details = {d.get("id"): d for d in client.details([item["id"] for item in batch])}
        for item in batch:
            detail = details.get(item["id"]) or {}
            folder = EXPORT_DIR / folder_name(item)
            old = known.get(item["id"], {}).get("folder")
            if old and old != folder.name and (EXPORT_DIR / old).is_dir():
                (EXPORT_DIR / old).rename(folder)
            folder.mkdir(parents=True, exist_ok=True)
            (folder / "transcript.md").write_text(render_transcript(item, detail), encoding="utf-8")
            summary = summary_text(detail)
            if summary:
                (folder / "summary.md").write_text(summary.rstrip() + "\n", encoding="utf-8")
            (folder / "raw.json").write_text(json.dumps({"item": item, "detail": detail}, ensure_ascii=False, indent=2),
                                             encoding="utf-8")
            has_audio = (folder / "audio.mp3").exists()
            if audio and not has_audio:
                try:
                    download(client.audio_url(item["id"]), folder / "audio.mp3")
                    has_audio = True
                except (PlaudError, OSError, urllib.error.URLError) as error:
                    log(f"  音频下载失败：{item.get('filename')}（{error}）")
            when = start_dt(item)
            known[item["id"]] = {
                "id": item["id"], "title": item.get("filename") or "", "folder": folder.name,
                "startTime": when.isoformat(timespec="minutes") if when else None,
                "durationMs": item.get("duration") or 0, "segments": len(segments(detail)),
                "hasSummary": bool(summary), "audio": has_audio, "fingerprint": fingerprint(item),
            }
            done += 1
            log(f"  [{done}/{len(pending)}] {item.get('filename') or item['id']}")
        save_index(index)
    save_index(index)
    result = {"listed": len(items), "exported": done, "total": len(known)}
    log(f"完成：本次导出 {done} 条，本地共 {len(known)} 条，目录 {EXPORT_DIR}")
    return result


# ---------------------------------------------------------------- cli

def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Plaud 中国区录音导出")
    sub = parser.add_subparsers(dest="command", required=True)
    p_export = sub.add_parser("export", help="增量导出转写与摘要")
    p_export.add_argument("--limit", type=int, help="只处理最新 N 条")
    p_export.add_argument("--audio", action="store_true", help="同时下载音频")
    p_export.add_argument("--force", action="store_true", help="忽略增量记录，全部重导")
    p_list = sub.add_parser("list", help="列出云端录音")
    p_list.add_argument("--limit", type=int, default=20)
    args = parser.parse_args(argv)
    try:
        if args.command == "export":
            export(limit=args.limit, audio=args.audio, force=args.force)
        else:
            for item in PlaudClient.from_settings().iter_files(args.limit):
                when = start_dt(item)
                print(f"{when.strftime('%Y-%m-%d %H:%M') if when else '----'}  {fmt_ms(item.get('duration')):>8}  "
                      f"{'转' if item.get('is_trans') else '-'}{'摘' if item.get('is_summary') else '-'}  "
                      f"{item.get('filename')}")
    except PlaudError as error:
        print(f"错误：{error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
