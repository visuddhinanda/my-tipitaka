# my-tipitaka — 目录使用规范

缅译三藏 ↔ WikiPali 巴利原文逐句对齐项目。仓库内有两条流水线，产物统一落在固定目录，**禁止在根目录散落临时文件**。

## 目录结构

| 路径 | 用途 | 说明 |
|---|---|---|
| `src/dahlia/` | dahlia 服务包（`python -m dahlia`） | `extract/`：缅译 HTML → 分块；`align/`：LLM 逐句对齐（巴利↔译文）；入口 `__main__.py` |
| `tools/` | WikiPali 对齐 CLI 工具链 | `fetch_book.py` → `make_tasks.py` → `align_daemon.py` → `check_align.py`；`launch_workers.sh` 并行 worker，`llm_dsh.sh` LLM 适配器；`upload_wikipali.py` 上传对齐产物；另有 `html2md.py` |
| `tools/legacy/` | 旧对齐逻辑备份 | 废弃的 spec 锚点切分方案，只读留档，勿改动 |
| `md/` | 缅译 markdown 源书 | `<book>.md`（cs_para 块），`make_tasks.py` 的输入 |
| `html/` | 缅译 HTML 源书 | dahlia `extract` 的输入；`index.jsonl` = 逐文件书目对照 + 工作进度（`status` 字段，见硬性规范 7） |
| `assets/` | 阅读器应用资源 | Books HTML、`databases/tipi_mm.db`、web 字体/样式；与对齐流水线无关，**勿动** |
| `data/wikipali/` | 巴利原文缓存 | `213.jsonl`（句）、`213-paras.json`（段目录，`fetch_book.py` 从本地 PostgreSQL 取） |
| `data/tasks/` | 对齐任务 | `<book>.jsonl`（每 cs_para 一条，`make_tasks.py` 产出） |
| `data/progress/` | 任务列表 + 状态 | `<book>.jsonl`（全部 cs_para 的 pending/ok/failed 与重试次数，resume 依据，`align_daemon.py` 维护） |
| `data/diff/` | 失败 diff 留档 | `<book>/<cs_para>.md`（3 次对齐失败的错误+last_align+原文，人工修正用） |
| `data/aligned/` | 对齐最终产物 | `<book>.jsonl`（上传行） |
| `data/align-llm/` | 对齐留档与失败 | `<book>-align.jsonl`、`failures.jsonl` |
| `data/logs/` | worker 日志 | `w1.log`–`w4.log` |
| `chunk/` | dahlia extract 输出 | `<book>/para_map.jsonl` + 每段 `{para_start}.txt`（译文）、`.json`（脚注） |
| `jsonl/` | dahlia align 输出 | `<book>/{stem}.jsonl`、`{stem}.md` 质量报告、`<book>_summary.csv` 总表 |
| `align/` | 旧 spec 对齐输出留档 | 如 `01_vinaya_01/spec_332.json` |
| `docs/` | 设计文档 | `ALIGN.md`：对齐方案与数据流，改动前先读；`PROBLEMS.md`：逐书对齐问题列表（误译/漏译/边界错开，新问题追加在末尾）；`UNUPLOADED.md`：未上传内容（缅译多出、无译文、标题、序跋）的去向与各书统计 |
| `.claude/` | 会话恢复文件 | `RESUME.md` 是 Claude Code 断点，不是项目文档 |

## 根目录规范

根目录**只放**项目级文件：`README.md`、`pyproject.toml`、`.gitignore`、`LICENSE`、`CLAUDE.md`、`wikipali-coverage.md`。其余一律进对应子目录。

## 硬性规范

1. **临时文件不进仓库、不落根目录**：调试脚本（`_build_*.py`、`verify_*.py` 之类）与中间数据（`_orig_*.txt`、`align_*.json` 之类）一律放 `/tmp/` 或本地 `tmp/`（已在 `.gitignore`），用完即删。
2. **可复用代码只进两处**：CLI 脚本 → `tools/`；库代码 → `src/dahlia/`。废弃逻辑移入 `tools/legacy/`，不留根目录副本。
3. **数据产物只进 `data/`、`chunk/`、`jsonl/`**，按 `<book>` 子目录组织。
4. **`config.toml` 不入库**（已 gitignore，dahlia 运行时配置）；备份（`*.orig`、`*.bak`）放 `tmp/`，不留根目录。
5. **产物不可手工编辑**：`chunk/`、`jsonl/`、`data/` 由工具生成，改结果就改源码重跑。
6. **上传生产环境前必须征得用户明确同意**：对生产 WikiPali（www/next 站点）执行真实写入（`tools/upload_wikipali.py` 不带 `--dry-run`、`wikipali write` 等）之前，**必须先问用户、获得确认后再执行**。`--dry-run` / `--prepare-only` 不受限。已上传过的书不得重复上传，除非用户明确要求。
7. **工作进度记在 `html/index.jsonl` 每行的 `status` 字段**：`待定`（默认）→ `正在对齐`（align_daemon 进行中）→ `已经对齐`（`data/aligned/<book>.jsonl` 生成）→ `已经上传`（wikipali 写入完成）。每推进一个里程碑就同步更新该字段；其余字段（`book`/`books`/`pali_book_id`/`link`/`html_paras`/`db_paras`）来自 `wikipali-coverage.md` 的对照表，不要手工改。`08_visuddhimagga_00` 对应巴利书 68（因缘谈，原表漏配）、`08_jataka_05` 跨两书（`books: [113, 114]`），属已知特例。

## 流水线（book 213 = 01_vinaya_01 为例）

```
① dahlia：html/<book>.html ──extract──▶ chunk/<book>/ ──align(llm_align)──▶ jsonl/<book>/
② wikipali：tools/fetch_book.py → data/wikipali/* ┐
           md/<book>.md ──tools/make_tasks.py ────┴─▶ data/tasks/<book>.jsonl
           data/tasks ──tools/align_daemon.py ──▶ data/align-llm/<book>-align.jsonl
                                                 + data/aligned/<book>.jsonl
           data/aligned/<book>.jsonl ──tools/upload_wikipali.py──▶ WikiPali
                                                 （字段转换后调用 wikipali-plugins 的 write）
```

细节、校验规则与断点续跑说明见 `docs/ALIGN.md`。
