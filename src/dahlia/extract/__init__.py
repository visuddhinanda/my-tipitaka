"""
extract.py
==========
从缅文律藏 HTML 提取译文，按巴利段落编号分 chunk 输出。

index.jsonl 格式：
    {"filename": "01_vinaya_01.html", "book": 213, "para_end": 18}

输出目录结构：
    chunk/{stem}/
        para_map.jsonl
        {para_start}.txt
        {para_start}.json   # 脚注（若有）

para_map.jsonl 格式：
    {"text": "1.txt", "para_start": 1, "para_end": 5, "mya_chars": 3821, "pali_chars": 2104}
"""

import json
import logging
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

from sqlalchemy import text as sa_text

logger = logging.getLogger(__name__)

ROOT      = Path(__file__).resolve().parent.parent.parent.parent
HTML_DIR  = ROOT / "html"
CHUNK_DIR = ROOT / "chunk"

CHUNK_SIZE = 5  # 每个 chunk 包含多少个段落号

# 缅文数字 → 阿拉伯数字
_MYA_DIGITS = str.maketrans("၀၁၂၃၄၅၆၇၈၉", "0123456789")


def myanmar_to_int(s: str) -> int | None:
    try:
        return int(s.strip().translate(_MYA_DIGITS))
    except (ValueError, AttributeError):
        return None


# ═════════════════════════════════════════════════════════════════════════════
# 读取 index.jsonl
# ═════════════════════════════════════════════════════════════════════════════

def load_index(start: int | None, end: int | None) -> list[dict]:
    """
    读取 html/index.jsonl，按行号筛选（1-based）。
    返回 [{"filename": ..., "book": ...}, ...]
    """
    index_path = HTML_DIR / "index.jsonl"
    if not index_path.exists():
        logger.error("找不到 %s", index_path)
        sys.exit(1)

    records: list[dict] = []
    with index_path.open(encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                records.append(json.loads(line))

    lo = (start or 1) - 1          # 转 0-based
    hi = (end or len(records))
    selected = records[lo:hi]
    logger.info(
        "index.jsonl 共 %d 条，处理第 %d–%d 条（共 %d 个文件）",
        len(records), lo + 1, hi, len(selected),
    )
    return selected


# ═════════════════════════════════════════════════════════════════════════════
# 巴利段落映射
# ═════════════════════════════════════════════════════════════════════════════

# _PARA_NUM_RE = re.compile(r"^\s*(\d+)\s*[.\u0964]")
_PARA_NUM_RE = re.compile(r"^\s*(\d+)\.")

def load_pali_para_map(conn, book_id: int) -> dict[int, tuple[int, int]]:
    """
    扫描 pali_texts，按 text 字段开头数字识别「段落号」。
    返回 {pali_para_no: (paragraph_min, paragraph_max)}
    paragraph_min/max 是数据库 paragraph 列的值。
    段落号 0 = 书最开头无编号的部分。
    """
    rows = conn.execute(
        sa_text(
            "SELECT paragraph, text FROM pali_texts "
            "WHERE book = :book and level = 100 ORDER BY paragraph"
        ),
        {"book": book_id},
    ).mappings().fetchall()

    if not rows:
        logger.warning("book=%d 在 pali_texts 中无记录", book_id)
        return {}

    para_map: dict[int, tuple[int, int]] = {}
    cur_no  = 0
    cur_min = rows[0]["paragraph"]

    for row in rows:
        db_id = row["paragraph"]
        m     = _PARA_NUM_RE.match(row["text"] or "")
        if m:
            new_no = int(m.group(1))
            if new_no != cur_no:
                # 保存上一段
                para_map[cur_no] = (cur_min, db_id - 1)
                cur_no  = new_no
                cur_min = db_id

    # 最后一段
    para_map[cur_no] = (cur_min, rows[-1]["paragraph"])

    logger.info("book=%d 巴利段落映射：%d 段", book_id, len(para_map))
    return para_map


def load_pali_char_count(
    conn, book_id: int, para_start: int, para_end: int
) -> int:
    """查询 pali_texts 中指定 paragraph 范围的文本总字符数（不含空白）。"""
    result = conn.execute(
        sa_text(
            "SELECT COALESCE(SUM(LENGTH(REGEXP_REPLACE(text, '\\s+', '', 'g'))), 0) "
            "FROM pali_texts "
            "WHERE book = :book AND paragraph >= :ps AND paragraph <= :pe"
        ),
        {"book": book_id, "ps": para_start, "pe": para_end},
    )
    return result.scalar() or 0


# ═════════════════════════════════════════════════════════════════════════════
# HTML 解析
# ═════════════════════════════════════════════════════════════════════════════

class BurmeseHTMLParser(HTMLParser):
    """
    解析缅文律藏 HTML。

    收集：
      paragraphs  : {para_no: [str, ...]}   段落正文（每个 <p>/<h> 一条）
      footnotes   : [(para_no, idx, body)]  脚注
    """

    _CONTENT_CLASSES = {"indent", "center", "title", "ending", ""}

    def __init__(self):
        super().__init__()

        self.paragraphs: dict[int, list[str]] = {}
        self._cur_para_no: int = 0

        # 当前块级元素状态
        self._in_block:    bool      = False
        self._block_tag:   str       = ""
        self._block_class: str       = ""
        self._block_buf:   list[str] = []

        # <span class="paragraph"> 状态
        self._in_para_span: bool      = False
        self._span_buf:     list[str] = []

        # 脚注
        self.footnotes: list[tuple[int, int, str]] = []

    # ── 工具 ─────────────────────────────────────────────────────────────────

    def _flush_block(self) -> str:
        t = "".join(self._block_buf).strip()
        self._block_buf = []
        return t

    def _append_to_para(self, text: str):
        if text:
            self.paragraphs.setdefault(self._cur_para_no, []).append(text)

    # ── SAX ──────────────────────────────────────────────────────────────────

    def handle_starttag(self, tag: str, attrs):
        attr = dict(attrs)
        cls  = attr.get("class", "")

        # <span class="paragraph"> 段落编号
        if tag == "span" and cls == "paragraph":
            # 不清空 _block_buf，span 前的内容暂留
            self._in_para_span = True
            self._span_buf     = []
            return

        # 块级标签：p 和 h1/h2/h3
        if tag == "p" or tag in ("h1", "h2", "h3"):
            self._in_block    = True
            self._block_tag   = tag
            self._block_class = cls
            self._block_buf   = []

    def handle_endtag(self, tag: str):

        # span.paragraph 结束 → 更新段落号，保留原始数字到正文
        if tag == "span" and self._in_para_span:
            raw = "".join(self._span_buf).strip()
            no  = myanmar_to_int(raw)
            if no is not None:
                # span 前积累的内容（若有）归入旧段落号
                pre = "".join(self._block_buf).strip()
                if pre:
                    self._append_to_para(pre)
                    self._block_buf = []
                # 更新段落号
                self._cur_para_no = no
            # 把缅文数字写回 _block_buf，保留到正文
            self._block_buf.append(raw)
            self._in_para_span = False
            self._span_buf     = []
            return

        # 块级标签结束
        if tag == self._block_tag and self._in_block:
            content        = self._flush_block()
            self._in_block = False

            if not content:
                return

            if self._block_class == "footnote":
                # 脚注编号：开头 ၁།  ၂།
                m = re.match(r"^([၀-၉]+)།\s*", content)
                if m:
                    idx  = myanmar_to_int(m.group(1)) or 0
                    body = content[m.end():]
                else:
                    idx  = 0
                    body = content
                self.footnotes.append((self._cur_para_no, idx, body))

            elif (
                self._block_tag in ("h1", "h2", "h3")
                or self._block_class in self._CONTENT_CLASSES
            ):
                self._append_to_para(content)

    def handle_data(self, data: str):
        if self._in_para_span:
            self._span_buf.append(data)
            return
        if self._in_block:
            self._block_buf.append(data)


# ═════════════════════════════════════════════════════════════════════════════
# 句子切分
# ═════════════════════════════════════════════════════════════════════════════

def split_sentences(text: str) -> list[str]:
    """以 ། 切分，保留分隔符，去空。"""
    parts  = re.split(r"(།)", text)
    result = []
    buf    = ""
    for part in parts:
        buf += part
        if part == "།":
            s = buf.strip()
            if s:
                result.append(s)
            buf = ""
    if buf.strip():
        result.append(buf.strip())
    return result


def para_to_lines(frags: list[str]) -> list[str]:
    """
    将一个段落的片段列表转为输出行。
    每个片段（对应一个 <p> 或 <h>）内部按 ། 切分，
    片段之间插入空行作为分隔。
    """
    lines: list[str] = []
    for i, frag in enumerate(frags):
        if not frag:
            continue
        if i > 0:
            lines.append("")          # 片段间空行
        sentences = split_sentences(frag)
        lines.extend(sentences)
    return lines


# ═════════════════════════════════════════════════════════════════════════════
# Chunk 分组
# ═════════════════════════════════════════════════════════════════════════════

def build_chunks(para_nos: list[int], chunk_size: int) -> list[list[int]]:
    """
    段落号 0 单独成一个 chunk（书头无编号部分）。
    其余按 chunk_size 分组。
    """
    chunks: list[list[int]] = []

    has_zero = 0 in para_nos
    numbered = [n for n in para_nos if n != 0]

    if has_zero:
        chunks.append([0])

    for i in range(0, len(numbered), chunk_size):
        chunks.append(numbered[i: i + chunk_size])

    return chunks


# ═════════════════════════════════════════════════════════════════════════════
# 入口
# ═════════════════════════════════════════════════════════════════════════════

def launch(db, start: int | None, end: int | None) -> None:
    logger.info("extract: start=%s end=%s", start, end)

    entries = load_index(start, end)

    for entry in entries:
        filename  = entry["filename"]
        book_id   = entry["book"]
        html_path = HTML_DIR / filename

        if not html_path.exists():
            logger.warning("文件不存在，跳过：%s", html_path)
            continue

        stem      = Path(filename).stem
        chunk_dir = CHUNK_DIR / stem
        chunk_dir.mkdir(parents=True, exist_ok=True)

        logger.info("══════ %s (book=%d) ══════", filename, book_id)

        # ── 解析 HTML ─────────────────────────────────────────────────────
        html   = html_path.read_text(encoding="utf-8")
        parser = BurmeseHTMLParser()
        parser.feed(html)

        para_nos = sorted(parser.paragraphs.keys())
        if not para_nos:
            logger.warning("%s: 未找到任何段落，跳过", filename)
            continue
        logger.info(
            "  缅文段落号：%s … %s（共 %d 段）",
            para_nos[0], para_nos[-1], len(para_nos),
        )

        # ── 分 chunk ──────────────────────────────────────────────────────
        chunks = build_chunks(para_nos, CHUNK_SIZE)

        with db.connect() as conn:

            # ── 巴利段落映射 ──────────────────────────────────────────────
            pali_map = load_pali_para_map(conn, book_id)

            # ── 逐 chunk 处理 ─────────────────────────────────────────────
            para_map_records: list[dict] = []

            for chunk_nos in chunks:
                if not chunk_nos:
                    continue

                chunk_start = chunk_nos[0]
                chunk_end   = chunk_nos[-1]

                # 正文行
                lines: list[str] = []
                for pno in chunk_nos:
                    frags       = parser.paragraphs.get(pno, [])
                    chunk_lines = para_to_lines(frags)
                    if lines and chunk_lines:
                        lines.append("")      # 段落间空行
                    lines.extend(chunk_lines)

                txt_name = f"{chunk_start}.txt"
                (chunk_dir / txt_name).write_text(
                    "\n".join(lines), encoding="utf-8"
                )

                # ── pali paragraph 范围 ───────────────────────────────────
                db_start: int | None = None
                db_end:   int | None = None
                for pno in chunk_nos:
                    if pno in pali_map:
                        s, e = pali_map[pno]
                        db_start = s if db_start is None else min(db_start, s)
                        db_end   = e if db_end   is None else max(db_end,   e)

                if db_start is None:
                    logger.warning(
                        "  chunk %s：段落号 %s 在 pali_map 中均未找到，"
                        "使用缅文段落号代替",
                        txt_name, chunk_nos,
                    )
                    db_start = chunk_start
                    db_end   = chunk_end

                # ── 缅文字符数 ────────────────────────────────────────────
                mya_chars = 0
                for pno in chunk_nos:
                    for frag in parser.paragraphs.get(pno, []):
                        mya_chars += len(re.sub(r"\s+", "", frag))

                # ── 巴利文字符数 ──────────────────────────────────────────
                pali_chars = load_pali_char_count(
                    conn, book_id, db_start, db_end
                )

                para_map_records.append({
                    "text":       txt_name,
                    "book":       book_id,
                    "para_start": db_start,
                    "para_end":   db_end,
                    "mya_chars":  mya_chars,
                    "pali_chars": pali_chars,
                })
                logger.info(
                    "  %s → 段落号 %d–%d → pali paragraph %d–%d"
                    " | 缅文 %d 字符 巴利 %d 字符",
                    txt_name, chunk_start, chunk_end,
                    db_start, db_end,
                    mya_chars, pali_chars,
                )

                # ── 脚注 ──────────────────────────────────────────────────
                chunk_set = set(chunk_nos)
                fn_list   = [
                    {"para": p, "index": i, "content": c}
                    for p, i, c in parser.footnotes
                    if p in chunk_set
                ]
                if fn_list:
                    fn_path = chunk_dir / f"{chunk_start}.json"
                    fn_path.write_text(
                        json.dumps(fn_list, ensure_ascii=False, indent=2),
                        encoding="utf-8",
                    )
                    logger.info(
                        "  脚注 → %s（%d 条）", fn_path.name, len(fn_list)
                    )

        # ── para_map.jsonl ────────────────────────────────────────────────
        map_path = chunk_dir / "para_map.jsonl"
        with map_path.open("w", encoding="utf-8") as f:
            for rec in para_map_records:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        logger.info("  para_map.jsonl → %d 条", len(para_map_records))

    logger.info("extract 完成")