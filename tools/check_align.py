#!/usr/bin/env python3
"""校验 LLM 的逐句对齐结果：缅文必须与输入原文**一字不差**。

分工（与旧的「切点锚串」方案不同）：
  · 对齐由 LLM 做——语义逐句配对，直接给出每句的缅文全文。
  · 本脚本不切分、不猜测，只做机械比对与结构校验；不通过就用 difflib
    逐字比对，把全部差异块报出来，供 LLM 修改。

输入 align.jsonl 每行：
  {"cs_para":332, "align":[{"n":1,"text":"缅文…"}, ...]}
  n = 该条译文覆盖几个巴利句。默认 1；**只有当缅译语序与巴利不一致、
  或缅译缺文/压缩而无法逐句切开时**才允许 n>1 把相邻巴利句并成一组。

校验（任一不过即整段打回）：
  1. sum(n) == 该任务的巴利句数；
  2. 句组不跨段（word_start/word_end 必须落在同一段）；
  3. 无空译文（无法对齐的文字必须并入相邻句，不得留空）；
  4. **顺序拼接后去空白 == 原缅文去空白**——一字不差，且顺序不得改变。
     不一致时用 difflib 报出全部差异块，定位到第几条译文。

参照 thai-tipitaka/tools/check_align.py 改写。
"""
import argparse, difflib, json, os, re, sys

flat = lambda s: re.sub(r"\s+", "", s)


# SequenceMatcher(None, 原文, 对齐)：delete = 原文有而对齐没有；insert = 对齐多出来的
KIND = {"replace": "改写了原文", "delete": "漏掉原文", "insert": "对齐多出（原文没有）"}


def diff_report(groups, want, max_blocks=12):
    """用 difflib 逐字比对，列出全部差异块，供 LLM 据此修改。

    差异定位到**第几条译文**，因为 LLM 是按条给文本的，报「第几字」不好用。
    """
    # 对齐侧的扁平坐标 → 条号
    bounds, pos = [], 0
    for i, g in enumerate(groups):
        pos += len(flat(g["text"]))
        bounds.append((pos, i + 1))

    def which(k):
        return next((n for end, n in bounds if k < end), len(groups))

    got = "".join(flat(g["text"]) for g in groups)
    w = flat(want)
    sm = difflib.SequenceMatcher(None, w, got, autojunk=False)
    ops = [o for o in sm.get_opcodes() if o[0] != "equal"]

    lines = [f"共 {len(ops)} 处差异（原文 {len(w)} 字 / 对齐 {len(got)} 字），逐字比对："]
    for tag, i1, i2, j1, j2 in ops[:max_blocks]:
        ctx = w[max(0, i1 - 20):i1]
        lines += [f"      · 第 {which(j1)} 条译文附近 — {KIND[tag]}",
                  f"        上文  …{ctx}",
                  f"        原文  【{w[i1:i2][:60]}】",
                  f"        对齐  【{got[j1:j2][:60]}】"]
    if len(ops) > max_blocks:
        lines.append(f"      …另有 {len(ops) - max_blocks} 处差异未列出")
    return "\n".join(lines)


def validate(task, groups):
    """校验一个任务的对齐结果 → (记录列表, 错误说明)。错误说明为 None 即通过。"""
    n_tot = sum(g.get("n", 1) for g in groups)
    if n_tot != task["n_sent"]:
        return None, f"句数不符：对齐覆盖 {n_tot} 句 vs 巴利 {task['n_sent']} 句"
    if any(not g.get("text", "").strip() for g in groups):
        return None, "有空译文（无法对齐的文字必须并入相邻句，不得留空）"
    joined = "".join(g["text"] for g in groups)
    if flat(joined) != flat(task["mm"]):
        return None, "译文与原文不一致——\n      " + diff_report(groups, task["mm"])

    book = task.get("pali_book", 213)
    rows, k = [], 0
    for g in groups:
        n = g.get("n", 1)
        seg = task["pali"][k:k + n]
        k += n
        if len({s["para"] for s in seg}) != 1:
            return None, f"句组跨段：{[s['para'] for s in seg]}（一条译文不能跨段）"
        rows.append({"book": book, "para": seg[0]["para"],
                     "word_start": seg[0]["ws"], "word_end": seg[-1]["we"],
                     "pali": " ".join(s["text"] for s in seg),
                     "text": g["text"].strip(),
                     "src": {"table": "my_tipi", "book": task["src_book"],
                             "cs_para": task["cs_para"]},
                     "n_pali": len(seg)}
                    | ({"note": g["note"]} if g.get("note") else {}))
    return rows, None


def main(a):
    tasks = {json.loads(l)["cs_para"]: json.loads(l) for l in open(a.tasks)}
    out, bad, done = [], [], set()

    for line in open(a.align):
        sp = json.loads(line)
        key = sp["cs_para"]
        t = tasks.get(key)
        if not t:
            bad.append((key, "任务不存在"))
            continue

        rows, err = validate(t, sp["align"])
        if err:
            bad.append((key, err))
            continue
        out += rows
        done.add(key)

    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    with open(a.out, "w") as f:
        for r in out:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    missing = [k for k in tasks if k not in done and k not in {b[0] for b in bad}]
    print(f"通过 {len(done)}/{len(tasks)} 个任务，{len(out)} 条 → {a.out}")
    if missing:
        print(f"未提交对齐：{missing[:20]}")
    for k, e in bad:
        print(f"  ✗ {k}: {e}", file=sys.stderr)
    return 1 if bad else 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--tasks", required=True)
    ap.add_argument("--align", required=True)
    ap.add_argument("--out", required=True)
    sys.exit(main(ap.parse_args()))
