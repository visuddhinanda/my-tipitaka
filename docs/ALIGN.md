# 缅译三藏 → WikiPali 逐句对齐（LLM 语义对齐）方案

> 状态：数据准备 ✅；任务生成 ✅；**对齐引擎（新逻辑）已完成并用 mock 端到端测试通过**。
> 旧逻辑（LLM 出「锚点切分 spec」、程序切字）保留在 `tools/legacy/` 作备份。
> 下一步：正式跑 `align_daemon.py`（当前 claude 到周额度，Aug 25 8pm UTC 后可用）。

## 1. 新对齐业务逻辑（参照 thai-tipitaka 阶段 2 改写）

### 数据流

```
md/<book>.md（缅译，cs_para 块）           本地 PostgreSQL（巴利，book:paragraph 句坐标）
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

1. **fetch_book.py**：从**本地 PostgreSQL**（wikipali 库）取整书巴利句缓存成 JSONL（断点续取，只读，不联网）。
   连接参数读 `config.toml` 的 `[postgresql]`（与 dahlia 共用，不入库），经 `psql` 查询。
   句子取自 `sentences` 的 `_System_Pali_VRI_` channel；段目录取自 `pali_texts` + `related_paragraphs`
   （cs_para 取最小值，与线上 v2/para-info 同口径）。收尾自动核对段覆盖，缺段报错退出。

2. **make_tasks.py**：按 cs_para 归并。
   - 缅文侧：该 cs_para 的全部块按序拼接（**排除 page 分页符与 h1–h4 标题**，
     与旧逻辑一致）；无正文块的 cs_para 跳过。
   - 巴利侧：paras json 中 `cs_para == N` 且 `level >= 100` 的段（目录标题段排除），
     从 jsonl 取句按 (para, ws) 排序。
   - 一个 cs_para 可跨多个段（最多 27 段）——LLM 在区间内整体切分。
   - **脚注**（md 的 `> ` 块）不进逐句流。HTML 脚注成组排在页末、每组从 ၁ 编号，正文里的
     引用标记是紧贴在词后的缅文数字（`မင်းကွန်း၁`）；`--` 分页符与脚注页不对应，所以在
     「上一组脚注之后到本组之前」的正文里按序号找标记（有「词 =」时先要求标记前正是该词），
     把数字换成占位符 `⟦nK⟧`，脚注正文存进任务的 `notes`；对齐通过后上传行里换成
     `{{note|脚注}}`。找不到标记的脚注写进 `data/tasks/<book>-notes-unplaced.jsonl`，不上传。

3. **对齐（LLM 做语义判断）**：直接给出每条缅文全文，程序不切分、不猜测。
   每条 `n` = 覆盖几个巴利句，默认 1。**切在哪里由 LLM 决定**——
   缅文长句跨越多个 wikipali 段落是正常现象。
   **硬性规则（prompt 内强调）**：
   - 不得改变缅译任何一个字、不得改变语序——只是划分界线，拼接必须与原文完全相同；
   - 只有缅译语序与巴利不一致 / 压缩 / 缺文时才允许 n>1 并句；
   - 巴利有、缅译整句没译（品末摄颂、偈后词注等）：`{"n":k,"none":true}`，不上传；
   - 缅译有、巴利完全没有（译者提要、巴利没有的整段经）：`{"n":0,"text":…}`，不上传；
     这两类记进 `data/align-llm/<book>-side.jsonl`（`no_translation` / `extra_mm`）；
   - 除 none 条外不得有空文本；`⟦nK⟧` 脚注标记不得拆开。

4. **check_align.py（机械校验，difflib）**：
   ① sum(n) == 巴利句数；② 无空译文（none 条除外，且 none 条不得带文字）；
   ④ 脚注占位符 `⟦nK⟧` 完整留在一条里；
   ③ **顺序拼接去空白 == 原文去空白（一字不差）**。
   校验**只负责字符是否一致**，不因译文跨段打回——跨段条目归到起始段，
   其余段记 `skipped_paras`（那些段没有译文）。
   ③ 不通过时用 `difflib.SequenceMatcher` 逐字比对，把**全部差异块**报回 LLM：
   定位到第几条译文、差异类型（漏掉原文 / 对齐多出 / 改写了原文）、
   原文片段、对齐片段、前 20 字上文。
   ⚠ `SequenceMatcher(None, 原文, 对齐)` 的 `delete` = 原文有而对齐没有，
   `insert` = 对齐多出来的——标签别弄反。

5. **align_daemon.py（守护进程）**：
   - 支持 `--cs N`（单个）/ `--lo A --hi B`（区间）/ 缺省（全部 cs_para）；缺省输出路径按任务里的 src_book 推导，不写死书名。
   - 任务列表 + 状态：`data/progress/<book>.jsonl` 含全部 cs_para 的
     `pending/ok/failed` 与尝试次数（追加式，最后一行为准）；崩溃后重跑同一命令即 resume（跳过 ok/failed，`--retry-failed` 重做 failed）。旧数据无进度文件时按对齐留档自动回填 ok。
   - 校验不过 → 独立修正提示词 + diff 回灌重改，**最多 3 次**；3 次仍不过 → 写
     `data/diff/<book>/<cs_para>.md`（错误 + last_align + 缅译原文 + 巴利原句，
     即使失败结果也不丢，供人工修正），并记入 `failures.jsonl`，**继续下一个任务**。
   - 修正轮用**独立的修正提示词**（以校验报告为中心，附当前对齐条目、缅译原文、
     巴利句列表），指导 LLM 按 diff 结果修正，**只输出被修正的条目**
     （`{"fix":[{"from":i,"to":j,"align":[…]}]}`，i/j 为上一版条目序号，按区间替换合并）；
     不拼接首次对齐提示词、不要求全量重出；没有可合并的上一版时才退回对齐提示词。
   - 撞配额/限流（含 "weekly limit"）→ 等 30 分钟重试同一任务，**不计入 3 次**。
   - 逐 cs_para 循环，每个 cs_para 都向 stdio 打状态行（▶/✓/✗/！），便于监控。
   - 并行：`bash tools/launch_workers.sh <book> [cs范围] [worker数]`——书名与范围都是参数，不写死；N 个 worker 共享任务/进度/结果文件。
   - LLM 调用默认 `claude -p --model sonnet --output-format text`（prompt 走 stdin），
     可用 `--llm` 换成任意同构命令（mock 测试用）。
   - **默认适配器用直连 API：`python3 tools/llm_direct.py`**（读 stdin，调 DeepSeek
     chat completions，每个任务 1 次请求，用量打到 stderr；模型用 `DSH_MODEL`
     环境变量选，默认 deepseek-v4-flash；凭据 DEEPSEEK_API_KEY 或 DSH_HOME/.credentials.yaml）。
     适配器默认 `thinking: {type: disabled}`（对齐任务不需要推理链，实测省 ~90%
     completion tokens；`LLM_THINKING=on` 可开回，用于疑难任务的重试——
     `LLM_THINKING=on python3 tools/align_daemon.py … --retry-failed`）。
     ⚠ **不要用 `bash tools/llm_dsh.sh` 跑批量对齐**——dsh headless 是完整 agent，
     每个 cs_para 会跑 4–6 个 agent 步骤（工具调用+推理链），实测一本 1233 任务的书
     产生 5343 次请求 / 192M token；直连适配器同样的书预计 ~1300 次请求 / 几 M token。
     `llm_dsh.sh` 只保留给交互式调试。

6. **对话 agent 模式（不用外部 LLM 账户）**：由 Claude Code 对话里的 agent 自己写对齐。
   - 出题：`python3 tools/align_daemon.py --tasks data/tasks/<book>.jsonl --next [--retry-failed]`
   - 交答案：`… --cs <N> --submit <答案.json> [--retry-failed]`
   - 校验、落盘、进度、3 次上限与守护进程共用同一套代码；未过的中间状态在 `tmp/agent/`。
   - 重做已通过的段：`… --cs <N> --redo --next` / `… --cs <N> --redo --submit <答案.json>`，
     以现有对齐为基线，可只交 fix；通过后替换该段旧结果，3 次不过保留原结果。不要与其他 worker 并行。
   - 缅译段号与巴利段界不一致时，在 `make_tasks.py` 里登记后重出任务：
     - `MOVE_TO_PREV`：某段开头 N 个正文块归到前一段；
     - `SPLIT_PARA`：缅译漏了段标（HTML 无 paragraph span），从某段第 N 个正文块起归入另一段；
     - `MERGE_NEXT`：译文落在邻段、单段内配不上时，把该段与其后 k 段合成一个任务。
       任务带 `"merged": [被并入的段]`；`--redo` 以各段现有对齐拼接为基线，通过后一并删掉这些段的旧结果。
     重出任务前先比对新旧任务文件，只有登记涉及的段应当变化。脚注占位符按全书顺序编号，
     重出后其他段的 ⟦nK⟧ 号可能整体移位（渲染出的 {{note}} 不变），重做这类段时占位符按出现顺序改成新号。

7. **顺序配对（`make_tasks.py --seq`，第二批起）**：缅译段号与 cs_para 不能逐号对应的书
   （段号按章/经/偈重起、区间段号「၁၀၀၀-၁၀၀၉」、ဝ 误作 ၀、并段、cs_para 本身在巴利里重起）。
   - 巴利单元：按 paragraph 顺序，cs_para 一变就开新单元；目录标题段（level<8）为 H 单元。
   - 缅文单元：md 的 `@@` 段标处与 h1–h4 标题处开新单元；编号取单元首块行首的缅文数字（区间展开）。
   - 两边编号序列做最长公共子序列式配对（difflib），配上的一对开新组，没配上的并入前一组；
     小组按 ≤30 句、≤9000 字打包成任务，任务内部的错位由对齐时处理，只有任务边界要求两边一致。
   - 任务键（`cs_para` 字段）= 任务第一个巴利段的 paragraph 号（全书唯一），另带 `cs`、`mm_nums` 供核对。
   - 缅译段号整段错位处在 `NUM_SHIFT` 登记（从某缅译号起加 delta）。
   - 出题后看每任务缅文/巴利字数比，偏离全书中位数 0.4×–2.5× 之外的任务边界多半错了，要先查。
   - `SEQ_START`：缅文从登记的（级别, 标题）起算，之前的译者序言不出题；`SEQ_MERGE` 合并错开的一片。
   - 合并后仍超长的组（巴利 >80 句或缅文 >2 万字）与故事模式一样用 `--cuts data/tasks/<book>-cuts.json` 切开，`--dump-long` 出目录给 agent 定切点（第 9 节）。分别论问答品缅文问句编 N、答句编 N+1，巴利 N+1、N+2 都是答句，答句译文会落进下一组；色蕴等处缅译把巴利 pe 略文全展开——都先登记 `SEQ_MERGE` 并成一组，再按小节切。
   - 没有 cs_para 的巴利正文段（巴利 68 书首）单独成一个不参与配对的单元，并入相邻组。

8. **注记体书（清净道论 `08_visuddhimagga_00`–`04`，第三批起）**：HTML 没有 `<span class="paragraph">`。
   `html2md.py` 自动识别（正文里有 `>မှတ်ချက်</p>`）：
   - 分页符是 `---`；每页 `<hr/>` 之后以「မှတ်ချက်」开头的一节是本页注记，记成 `> ` 脚注块；
   - 段号写在正文块首「[巴利本页码]† N။」，按单调递增认（跳幅 ≤ `LEAD_MAX_JUMP`，ဝ 当 ၀），
     `CS_START` 登记从哪个标题之后开始认（之前的序言编号不是段号）；段号按章重起的书登记在 `CS_FREE`（任何块首数字都认），走 `--seq`；
   - 正文注号 `<sup><b>N</b></sup>` 记成 `⁽N⁾`，`make_tasks` 按它锚定注记（注记编号形如「၁-」），
     注记节开头没编号的块是上一页末条注记的续文，接到那条后面。
   `make_tasks.py` 对这类书另外：去掉页码标记「[၅၇]†」和没配上注记的 `⁽N⁾`；
   被分页和页末注记截断的一句接回上一块（`join_pages`）。
   - `--attach`：缅译没写段号的巴利 cs_para（译文并在前一段里）把巴利句接到前一个任务末尾，任务带 `"attached"`。
   - 巴利 64 有些段号标题段（level 8）里就是整段正文，这类段的句子也出题（只有「N.」的句子不出）。
   - 1–4 册按段号出题（`--attach`），00 册（因缘谈 ↔ 巴利 68，段号是《大史》偈号等、按节重起）用 `--seq`。

9. **按故事配对（`--story`，法句注 `08_dhammapada_01/02` ↔ 巴利 122，本生注 `08_jataka_01`–`05` ↔ 巴利 110–114，第四批起）**：
   缅译正文没有巴利段号，以故事为单位配对。
   - 巴利故事 = level 4 的「N. …vatthu」标题（本生注是 level 4/5 的「[N] k. …jātakavaṇṇanā」）到下一个故事或品/集标题（level ≤ 3）为止；
     缅文故事 = h2「N။ …」/「N - …」到下一个 h1/h2；缅文 h3/h4 是译者小标题，不出题。
   - 两边编号都按品（集）从 1 重起：先把「每品几个故事」的序列对齐，定出这一册在巴利书里的位置，品内按编号配。
     本生注第 5 册跨两本巴利书：`--paras`/`--cst` 逗号分隔，句子带 `book`，`check_align` 按句子的 book 出行；任务键 = 段号 + 1000000×书序。
   - `--verses`（本生注）：故事内按偈号再切。缅文块首「N။」与巴利 cs_para 同是偈号，只是起点不同，两边各减去本故事首个偈号后做顺序配对；
     故事开头沿用上一故事末偈号的巴利散文段当作无偈号。
   - 法句注缅译不抄巴利偈原文，故事内没有锚点：长组（巴利 >80 句或缅文 >2 万字）由 agent 读 `--dump-long` 的分段目录定切点，
     存 `data/tasks/<book>-cuts.json`（`{"组首巴利段号": [[巴利段号, 缅文块序号, 缅文块开头], …]}`），`--cuts` 读入切开；切点开头文字对不上即报错。
   - 本生注第 1 册缺巴利 110 的因缘谈（段 28–862），第 6、7 册是文学体改写的十大本生，不对齐。
   - 出题后按故事看缅/巴字数比（正常 0.6–2），整故事偏离的多半配错了。
   - 偈号细则（`--verses`）：
     - 巴利故事里第一个偈号段（level 8「N.」）之前的散文都算无偈号（有的书标题处就换成本故事偈号，有的沿用上一故事末偈号）。
     - 缅文块首「N။」后第一小节是缅甸语散文（含 း ့ သည် ၏，如「第七个梦」、列举清单）时不当偈号。
     - 两边偈号起点不同：取让最多偈号对上的差值，平局取 |差值| 小的。
     - 缅文先连列几首偈原文、再从头编号给释义（同一偈号出现两次）：后一次不当分界，两次之间的组并成一组。
     - 同一故事里相邻两组（及打包后的相邻任务）缅/巴比一高一低（>2.5× 与 <0.35× 中位数）自动合并；
       比值没到门槛的个别情况在 `STORY_JOIN` 登记（书, 首组首段, 组数）。
   - `join_pages` 不把换页后以「N။」起头的块接到前一块（偈常在换页后开始，前句以「-」结尾）。
   - 重出任务用 `--supersede 旧任务文件`：消失的旧键记进取代它的新任务的 `merged`，新任务通过时
     `align_daemon` 删掉旧键的结果（不必 `--redo`）；内容变了而键还在的已完成任务要 `--cs K --redo`。
   - 大集十大本生（`08_jataka_06` ↔ 巴利 115、`08_jataka_07` ↔ 巴利 117）：巴利本生标题在 level 6
     （「[538]1. …」）；缅文本生标题无「N။」编号且一个本生有「ပဏာမ」「…ဝတ္ထု」几个 h1/h2，按
     `MM_STORY_NAMES` 登记的本生名依次开故事。缅文没有偈号，不加 `--verses`，每个本生靠切点切开。
   - `PAREN_NOTE_BOOKS`（同上两册）：译者括号说明转脚注——整段（可跨几段，配平处之后的文字留作正文）
     或句中 ≥`PAREN_MIN`（40）字的括号 → `⟦nK⟧` 占位，对齐后成 `{{note|…}}`；短括号（名相注）留在正文。
     源文件里没闭合的括号无法判断范围，留在正文。
     括号里其实是巴利译文的（逐条判别过），开头登记在 `data/tasks/<book>-parenkeep.json`，不转脚注、留在正文对齐
     （第 6 册 156 条中 19 条）。括号放回正文会改变缅文块序号；`apply_cuts` 按块开头找回切点，并把已发现的
     序号偏移带到后面的切点上。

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
- validate() 单测：句数不符 / 空译文 / 漏字 diff 三种拒绝路径全部生效；跨段不拒绝（归起始段 + skipped_paras）。
- 真实 claude CLI 的周额度报错能被 QUOTA 正则识别。

## 4. 待决（上传前，参照 thai 方案）

- 缅译署名与版权问题（上传阶段再议，本轮不做上传）。
