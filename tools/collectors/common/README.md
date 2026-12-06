# 按天总索引

## 做什么

读知识库的 `raw/` 和 `sources/`，生成 `concepts/timeline.md`：一天一行，列出这一天有几条录音、哪些聊天、对 agent 说了几条话，回顾写在哪一页。想知道「某天发生了什么」，先看这一页。

## 怎么跑

```bash
python3 day_index.py --wiki ~/my-wiki
```

每次都整页重写，可以随时重跑，一般整理完一天跑一次。

## 认哪些原件

- `raw/plaud/<YYYYMMDD-HHMM-…>/`：一条录音一个文件夹
- `raw/agents/<YYYY-MM-DD>.md`：对 agent 说的话
- `raw/<应用>/<会话>/<YYYY-MM-DD>.md`：任意聊天应用，一个应用一列。会话文件夹名以 `_` 开头的不计
- 回顾页：`sources/` 里文件名以 `YYYYMMDD` 结尾的算那一天；标题写成 `YYYY-MM-DD ~ MM-DD` 的算一段

生成的页面带 `generated_by`，llm-wiki-ytplus 的体检不会要求拆分它。
