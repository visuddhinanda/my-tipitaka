# 缅译三藏 → WikiPali 逐句对齐（LLM 语义对齐）方案

> 状态：数据准备 ✅；任务生成 ✅；**对齐引擎（新逻辑）已完成并用 mock 端到端测试通过**。
> 旧逻辑（LLM 出「锚点切分 spec」、程序切字）保留在 `tools/legacy/` 作备份。
> 下一步：正式跑 `align_daemon.py`（当前 claude 到周额度，Aug 25 8pm UTC 后可用）。

## 1. 新对齐业务逻辑（参照 thai-tipitaka 阶段 2 改写）

### 数据流

```
md/<book>.md（缅译，cs_para 块）           wikipali（巴利，book:paragraph 句坐标）
        │                                          │
        │                                  tools/fetch_book.py
        │                                   → data/wikipali/213.jsonl（巴利句）
        │                                   → data/wikipali/213-paras.json（段目录，
        │                                      含 cs_para ↔ paragraph 映射）
        ▼                                          ▼
        └──────── tools/make_tasks.py ─────────────┘
                        │  每个 cs_para 一个任务：
                        │  {"cs_para","paras","n_sent","pali":[…],"mm":"缅文全文"}
                        ▼
                 tools/align_daemon.py（LLM 语义切分 + 校验 + 修正循环）
                        │  通过 → data/align-llm/<book>-align.jsonl（对齐输入留档）
                        │        + data/aligned/<book>.jsonl（上传行）
                        └  3 次修正仍不过 → data/align-llm/failures.jsonl
```

### 各步要点

1. **fetch_book.py**：抓整书巴利句缓存成 JSONL（断点续抓）。
   ⚠ **必须带 `--limit 5000`**：不带时 API 每批静默截断到 200 句
   （第一批就丢了 paras 48–52 共 58 句）。收尾自动核对段覆盖，缺段报错退出。

2. **make_tasks.py**：按 cs_para 归并。
   - 缅文侧：该 cs_para 的全部块按序拼接（**排除 page 分页符与 h1–h4 标题**，
     与旧逻辑一致）；无正文块的 cs_para 跳过。
   - 巴利侧：paras json 中 `cs_para == N` 且 `level >= 100` 的段（目录标题段排除），
     从 jsonl 取句按 (para, ws) 排序。
   - 一个 cs_para 可跨多个段（最多 27 段）——LLM 在区间内整体切分。

3. **对齐（LLM 做语义判断）**：直接给出每条缅文全文，程序不切分、不猜测。
   每条 `n` = 覆盖几个巴利句，默认 1。
   **硬性规则（prompt 内强调）**：
   - 不得改变缅译任何一个字、不得改变语序——只是划分界线，拼接必须与原文完全相同；
   - 只有缅译语序与巴利不一致 / 压缩 / 缺文时才允许 n>1 并句；
   - **无法对齐的文字一律并入下一句，任何条目不得为空文本**；
   - 句组不得跨 wikipali 段落。

4. **check_align.py（机械校验，difflib）**：
   ① sum(n) == 巴利句数；② 无空译文；③ 句组不跨段；
   ④ **顺序拼接去空白 == 原文去空白（一字不差）**。
   ④ 不通过时用 `difflib.SequenceMatcher` 逐字比对，把**全部差异块**报回 LLM：
   定位到第几条译文、差异类型（漏掉原文 / 对齐多出 / 改写了原文）、
   原文片段、对齐片段、前 20 字上文。
   ⚠ `SequenceMatcher(None, 原文, 对齐)` 的 `delete` = 原文有而对齐没有，
   `insert` = 对齐多出来的——标签别弄反。

5. **align_daemon.py（守护进程）**：
   - 校验不过 → diff 结果回灌重改，**最多 3 次**；仍不过写入 `failures.jsonl`
     （含 cs_para、paras、error、last_align），跳到下一个任务。
   - 撞配额/限流（含 "weekly limit"）→ 等 30 分钟重试同一任务，**不计入 3 次**。
   - 断点续跑：已完成/已记错的 cs_para 从输出文件读回，不重做。
   - LLM 调用默认 `claude -p --model sonnet --output-format text`（prompt 走 stdin），
     可用 `--llm` 换成任意同构命令（mock 测试用）。

### 输出行格式（data/aligned/*.jsonl，一行一条）

```json
{"book": 213, "para": 1414, "word_start": 2, "word_end": 18,
 "pali": "…", "text": "缅译…",
 "src": {"table": "my_tipi", "book": "01_vinaya_01", "cs_para": 332},
 "n_pali": 2}
```

## 2. 已就绪的数据（book 213 = 01_vinaya_01）

- `data/wikipali/213-paras.json`：2475 段；cs_para 1–662 ↔ paragraph 连续无缝隙。
- `data/wikipali/213.jsonl`：8842 句，段覆盖 3–2477 完整（终检通过）。
- `data/tasks/01_vinaya_01.jsonl`：**662 个任务 / 8763 句**（0 跳过）。
  8842 − 79 个目录标题句（level<100）= 8763，账面吻合。

## 3. 测试记录

- mock LLM（`/tmp/mock_llm.py` + `/tmp/build_mock_cfg.py`，cs_para 332）：
  第 1 次故意漏字 → diff 报告 → 第 2 次改对 → **通过，9 条**；
  恒错 mock → 3 次失败 → 记入 failures.jsonl（含 diff 报告与 last_align）。
- validate() 单测：句数不符 / 空译文 / 跨段 / 漏字 diff 四种拒绝路径全部生效。
- 真实 claude CLI 的周额度报错能被 QUOTA 正则识别。

## 4. 待决（上传前，参照 thai 方案）

- 缅译署名与版权问题（上传阶段再议，本轮不做上传）。
