# Plaud 录音

把 Plaud 中国区（web.plaud.cn）的录音导出到本地：转写、AI 摘要、原始 JSON，可选音频。再加几样整理录音时用得上的小工具。

Plaud 官方的开发者接口只支持国际版 plaud.ai，中国区没有公开接口。这里用的是网页版接口 `api.plaud.cn`：它不是官方接口，Plaud 改版后可能失效。脚本只调用读取类接口（词条同步除外，见下），不改云端的录音。接口路径参考开源项目 arbuzmell/plaud-api（国际版）。

## 取令牌

1. 浏览器登录 https://web.plaud.cn ，打开开发者工具的 Console。
2. 粘贴 `get-token.js` 全文，回车。令牌会被复制到剪贴板，控制台只显示首尾几位。如果本地存储里找不到，它会监听请求，你点开任意一条录音就能抓到。
3. 在本目录建 `.env`，写一行 `PLAUD_TOKEN=<粘贴>`，再 `chmod 600 .env`。

令牌等于完整的登录权限，不要发给任何人，也不要提交到仓库。访问令牌有效期约一天；`.env` 里另有 `PLAUD_REFRESH_TOKEN` 和 `PLAUD_WORKSPACE_ID` 时，脚本会在快到期时自动换新。

## 导出

```bash
python3 plaud_export.py list               # 只列出最近的录音
python3 plaud_export.py export             # 增量导出转写和摘要
python3 plaud_export.py export --audio     # 连音频一起下载
```

- 时区：环境变量 `PLAUD_TZ`（如 `Asia/Shanghai`），默认本机时区。
- 输出目录：环境变量 `PLAUD_EXPORT_DIR`，默认本目录 `exports/`。
- 每条录音一个文件夹 `exports/<日期_时间>_<标题>_<ID前8位>/`：`transcript.md`、`summary.md`、`raw.json`，可选 `audio.mp3`。`exports/index.json` 记增量：录音没变就跳过。

**放进知识库**：把每条录音的 `transcript.md` 和 `summary.md` 拷到知识库的 `raw/plaud/<YYYYMMDD-HHMM-ID前8位>/`。原件不改，只追加。Plaud 的摘要只当目录用：它会编人名、把旁边播放的视频当成会议。写进知识库的事，要在转写原文里找到原话。

## 可选：音频单放一个仓库（`sync_audio.py`）

几百小时的音频不适合放进每台机器都要克隆的知识库。先建一个私有仓库（建议开 Git LFS）并克隆到本地，然后：

```bash
AUDIO_REPO=~/plaud-audio WIKI_DIR=~/my-wiki python3 sync_audio.py --dry-run
AUDIO_REPO=~/plaud-audio WIKI_DIR=~/my-wiki python3 sync_audio.py
```

文件夹名和 `raw/plaud/` 下的一致，音频和原文对得上。回顾页里写明音频在哪个仓库。

## 可选：语音词条同步（`glossary_sync.py`）

人名、项目名老被转写写错时，在知识库里放一页词条表（默认 `concepts/voice-glossary.md`，表格第一列是词条），然后：

```bash
WIKI_DIR=~/my-wiki python3 glossary_sync.py --dry-run
WIKI_DIR=~/my-wiki python3 glossary_sync.py
```

它把词条写进 Plaud 账号的「自定义术语」（只增不删）。这是唯一会写 Plaud 的地方。同时生成 `raw/glossary/terms.txt` 和 `terms.csv`，给 Typeless 等其它语音工具批量导入。

## 可选：回顾稿校准（`review_refs.py`、`review_coverage.py`）

如果你让 agent 每天先写一份回顾稿（JSON）给你确认，再写进知识库，这两个脚本防两类错：试听时间点不准，以及整段会议漏掉。回顾稿放在 `REVIEWS_DIR`（默认本目录 `reviews/`），文件名 `<key>.json`，key 是 `2026-12-02` 或 `2026-11-23_2026-11-28`。

```json
{
  "key": "2026-12-02",
  "range": ["2026-12-02", "2026-12-02"],
  "discuss": [
    {"id": "d1", "title": "要聊的事", "detail": "理解和依据", "question": "要你回答的一句话",
     "refs": [{"rec": "录音 ID 前 8 位", "at": "2:20:47", "quote": "要让你听到的那句原文"}]}
  ],
  "speakers": [{"id": "s1", "rec": "录音 ID 前 8 位", "at": "4:05", "speaker": "Speaker 4", "guess": "猜是谁", "basis": "依据"}],
  "covered": [{"rec": "录音 ID 前 8 位", "from": "3:42", "to": "4:54", "what": "周会", "card": "d1"}]
}
```

- `review_refs.py <key> [--write]`：按 `quote` 在转写里找到那句话，再切出那段音频，用 Whisper 重新识别、按逐字时间定位到那一秒，写回 `at`。对不上的标 ✗，退出码 1。依赖 `ffmpeg` 和 `mlx-whisper`（Apple 芯片；别的机器把 `listen()` 换成任何带逐字时间戳的 Whisper 实现）。`--no-listen` 只按段落估算，不听。
- `review_coverage.py <key>`：把每条录音按 15 分钟切格，转写超过 1200 字的格子算「有内容」。一格里既没有试听点、也没在 `covered` 里交代（写进了哪张卡，或者 `"skip": true` 写明为什么跳过）的，就列出来，退出码 1。

## 没带的

我们自己还有一个本地网页面板，用来看回顾稿、点对或纠正、从时间点试听认人。它和我们的私人数据绑得太紧，没放出来；上面两个脚本是它背后的检查逻辑。
