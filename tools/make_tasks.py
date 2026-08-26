#!/usr/bin/env python3
"""对齐输入：按 cs_para 生成「巴利句 + 缅文文本」任务包。

- 缅文侧：取 md 中该 cs_para 的全部块（排除 page 分页符与 h1-h4 标题），
  按原文顺序拼接成待切分文本。标题块不进逐句流（与旧逻辑一致）。
- 巴利侧：paras json 里 cs_para == N 的全部段（排除 level<100 的目录标题段），
  从 cst jsonl 取句，按 (para, ws) 排序。
- 一个 cs_para 可能对应多个 wikipali 段——LLM 需在这个区间内整体切分。

参照 thai-tipitaka/tools/make_tasks.py 改写。
"""
import argparse, io, json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from html2md import parse_md  # noqa: E402

SKIP_KINDS = ("page", "h1", "h2", "h3", "h4")


def md_meta(md_path):
    meta = {}
    with io.open(md_path, encoding="utf-8") as f:
        body = f.read()
    if body.startswith("---\n"):
        head = body.split("---\n", 2)[1]
        for line in head.splitlines():
            k, _, v = line.partition(":")
            meta[k.strip()] = v.strip()
    return meta


def main(a):
    blocks = parse_md(io.open(a.md, encoding="utf-8").read())
    mm = {}
    for k, t, c in blocks:
        if c is None or k in SKIP_KINDS:
            continue
        mm.setdefault(c, []).append(t)

    cs_map = {}
    for x in json.load(open(a.paras)):
        cs = x.get("cs_para")
        if cs is not None and x["level"] >= 100:
            cs_map.setdefault(cs, []).append(x["paragraph"])

    sents = {}
    for l in open(a.cst):
        r = json.loads(l)
        sents.setdefault(r["para"], []).append(r)
    for v in sents.values():
        v.sort(key=lambda r: r["ws"])

    meta = md_meta(a.md)
    tasks = []
    for cs in sorted(mm):
        if not (a.lo <= cs <= a.hi):
            continue
        paras = sorted(cs_map.get(cs, []))
        pali = [{"para": p, "ws": s["ws"], "we": s["we"], "text": s["text"]}
                for p in paras for s in sents.get(p, [])]
        text = "\n".join(mm[cs]).strip()
        if not text:
            print(f"  跳过 cs_para {cs}：无正文块（仅标题/分页）", file=sys.stderr)
            continue
        if not pali:
            print(f"  跳过 cs_para {cs}：无对应巴利句（paras {paras}）", file=sys.stderr)
            continue
        tasks.append({"cs_para": cs, "paras": paras, "n_sent": len(pali),
                      "pali_book": meta.get("pali_book", ""),
                      "src_book": os.path.basename(a.md)[:-3],
                      "pali": pali, "mm": text})

    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    with open(a.out, "w") as f:
        for t in tasks:
            f.write(json.dumps(t, ensure_ascii=False) + "\n")
    print(f"{len(tasks)} 个任务，共 {sum(t['n_sent'] for t in tasks)} 句 → {a.out}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--md", required=True)
    ap.add_argument("--paras", required=True)
    ap.add_argument("--cst", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--lo", type=int, default=0)
    ap.add_argument("--hi", type=int, default=10**9)
    main(ap.parse_args())
