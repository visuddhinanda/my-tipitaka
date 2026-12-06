#!/usr/bin/env python3
"""从本地 PostgreSQL（wikipali 库）取某书全部段落的巴利原文句子，缓存成 JSONL（可断点续取）。

连接参数读 config.toml 的 [postgresql]（不入库），全程只读，不联网。

每行一句：{"book":213,"para":5,"ws":2,"we":22,"text":"…","marks":[["T",1,1],…]}
`marks` 是 CST 内嵌的版本页码（T=สยามรัฐ, P=PTS, M=缅甸, V=VRI），
形如 <code>T1.1</code> → ("T", 册, 页)。

用法：
    python3 tools/fetch_book.py <book> <start_para> <end_para> \
        --out data/wikipali/<book>.jsonl \
        [--paras data/wikipali/<book>-paras.json]

--paras 另把整书段目录（pali_texts + related_paragraphs，含 cs_para 映射）落盘。
参照 thai-tipitaka/tools/fetch_book.py 改写。
"""
import argparse, json, os, re, subprocess, sys, tomllib

CODE = re.compile(r"<code>([A-Za-z])(\d+)\.(\d+)</code>")
PALI_CHANNEL = "_System_Pali_VRI_"
TAG = re.compile(r"<[^>]+>")


def load_config(path):
    """config.toml 的 [postgresql]（与 dahlia 共用：host/port/user/password/db-name）。"""
    try:
        with open(path, "rb") as f:
            return tomllib.load(f)["postgresql"]
    except FileNotFoundError:
        raise SystemExit(f"找不到 {path}：请建 config.toml 并填 [postgresql] "
                         "host / port / user / password / db-name（该文件不入库）")
    except KeyError:
        raise SystemExit(f"{path} 里没有 [postgresql] 一节")


def query(cfg, sql):
    """只读查询：sql 每行返回一个 JSON。用 psql，不引入数据库驱动依赖。"""
    env = dict(os.environ, PGPASSWORD=str(cfg.get("password", "")),
               PGOPTIONS="-c default_transaction_read_only=on", PGCLIENTENCODING="UTF8")
    r = subprocess.run(["psql", "-w", "-X", "-A", "-t", "-v", "ON_ERROR_STOP=1",
                        "-h", str(cfg["host"]), "-p", str(cfg["port"]), "-U", cfg["user"],
                        "-d", cfg["db-name"], "-c", sql],
                       capture_output=True, text=True, env=env)
    if r.returncode != 0:
        raise SystemExit("查询本地数据库失败：" + r.stderr.strip()[:800])
    return [json.loads(l) for l in r.stdout.splitlines() if l]


def fetch_paras(cfg, book, lo, hi):
    """lo–hi 段的段目录；字段与 cs_para 口径同 WikiPali v2/para-info（一本书可含多个顶层章节）。"""
    return query(cfg, f"""
        WITH anchor AS (
            SELECT para, min(book_name) AS book_name, min(cs_para) AS cs_para
            FROM related_paragraphs WHERE book = {book} AND cs_para > 0 GROUP BY para)
        SELECT json_build_object('book', t.book, 'paragraph', t.paragraph, 'toc', t.toc,
            'level', t.level, 'length', t.lenght, 'chapter_len', t.chapter_len,
            'book_name', a.book_name, 'cs_para', a.cs_para)
        FROM pali_texts t
        LEFT JOIN anchor a ON a.para = t.paragraph
        WHERE t.book = {book} AND t.paragraph BETWEEN {lo} AND {hi} ORDER BY t.paragraph""")


def fetch_sentences(cfg, book, lo, hi):
    """_System_Pali_VRI_ channel 的巴利原文句（含内嵌页码标记）。"""
    return query(cfg, f"""
        SELECT json_build_object('book', s.book_id, 'paragraph', s.paragraph,
            'word_start', s.word_start, 'word_end', s.word_end, 'content', s.content)
        FROM sentences s JOIN channels c ON c.uid::text = s.channel_uid::text
        WHERE c.name = '{PALI_CHANNEL}' AND s.book_id = {book}
          AND s.paragraph BETWEEN {lo} AND {hi} AND s.deleted_at IS NULL
        ORDER BY s.paragraph, s.word_start""")


def parse(html):
    marks = [(m.group(1), int(m.group(2)), int(m.group(3))) for m in CODE.finditer(html)]
    text = TAG.sub("", CODE.sub("", html))
    return re.sub(r"\s+", " ", text).strip(), marks


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("book", type=int)
    ap.add_argument("start", type=int)
    ap.add_argument("end", type=int)
    ap.add_argument("--out", required=True)
    ap.add_argument("--paras")
    ap.add_argument("--config", default="config.toml")
    a = ap.parse_args()
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    cfg = load_config(a.config)

    if a.paras:
        d = fetch_paras(cfg, a.book, a.start, a.end)
        if not d:
            raise SystemExit(f"{a.book}:{a.start}–{a.end} 在 pali_texts 中没有记录")
        os.makedirs(os.path.dirname(a.paras) or ".", exist_ok=True)
        json.dump(d, open(a.paras, "w"), ensure_ascii=False, indent=1)
        print(f"{a.paras}: {len(d)} 段")

    done = set()
    if os.path.exists(a.out):
        done = {json.loads(l)["para"] for l in open(a.out)}
    todo = [p for p in range(a.start, a.end + 1) if p not in done]
    print(f"待抓 {len(todo)} 段（已有 {len(done)} 段）", flush=True)

    want = set(todo)
    with open(a.out, "a") as f:
        for rec in (fetch_sentences(cfg, a.book, todo[0], todo[-1]) if todo else []):
            if rec["paragraph"] not in want:
                continue
            text, marks = parse(rec.get("content") or "")
            f.write(json.dumps({"book": rec["book"], "para": rec["paragraph"],
                                "ws": rec["word_start"], "we": rec["word_end"],
                                "text": text, "marks": marks},
                               ensure_ascii=False) + "\n")

    # 收尾核对：已有段 + 本轮段 是否全覆盖
    have = {json.loads(l)["para"] for l in open(a.out)}
    missing = sorted(set(range(a.start, a.end + 1)) - have)
    if missing:
        print(f"⚠ 仍缺 {len(missing)} 段：{missing[:20]}…（本地库没有这些段）",
              file=sys.stderr)
        sys.exit(1)
    print(f"完成 → {a.out}")
