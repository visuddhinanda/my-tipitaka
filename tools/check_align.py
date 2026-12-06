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
  2. 无空译文（无法对齐的文字必须并入相邻句，不得留空）；
  3. **顺序拼接后去空白 == 原缅文去空白**——一字不差，且顺序不得改变。
     不一致时用 difflib 报出全部差异块，定位到第几条译文。

切在哪由 LLM 决定：一条译文可以盖住多个 wikipali 段（缅文长句跨段是正常现象），
本校验**不**因跨段打回；输出行归到起始段，其余段记 skipped_paras。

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


NOTE_RE = re.compile(r"⟦(n\d+)⟧")


def check_groups(task, groups):
    """结构校验 → 错误说明或 None。

    条目三种：普通 {"n":k,"text":…}（k≥1）；
    {"n":k,"none":true} = 这 k 句巴利缅译没有译文（不上传）；
    {"n":0,"text":…} = 缅译多出、巴利没有的文字（不上传，另存清单）。
    """
    for i, g in enumerate(groups, 1):
        if not isinstance(g, dict):
            return f"第 {i} 条不是对象"
        n = g.get("n", 1)
        if not isinstance(n, int) or n < 0:
            return f"第 {i} 条 n 不是非负整数"
        if g.get("none"):
            if n < 1:
                return f"第 {i} 条标了 none，n 必须 ≥1"
            if g.get("text", "").strip():
                return f"第 {i} 条标了 none 却有文字（none 条不能带 text）"
        elif not g.get("text", "").strip():
            return f"第 {i} 条是空译文（巴利无译文请标 none:true）"
        elif n > 0 and re.fullmatch(r"[\s၀-၉0-9။၊.()\-]*", g["text"]):
            return f"第 {i} 条只有段号/标点（段号要和第一句译文放在同一条）"
        elif n > 0 and re.fullmatch(r"\s*။\s*[လပ]\s*။\s*", g["text"]):
            return (f"第 {i} 条只有省略号「။လ။」：这几句巴利缅文略去了，"
                    f"请写成 {{\"n\":0,\"text\":\"။လ။\"}} 加 {{\"n\":k,\"none\":true}}")
    n_tot = sum(g.get("n", 1) for g in groups)
    if n_tot != task["n_sent"]:
        return f"句数不符：对齐覆盖 {n_tot} 句 vs 巴利 {task['n_sent']} 句"
    joined = "".join(g.get("text", "") for g in groups)
    if flat(joined) != flat(task["mm"]):
        return "译文与原文不一致——\n      " + diff_report(
            [g | {"text": g.get("text", "")} for g in groups], task["mm"])
    for i, g in enumerate(groups, 1):
        t = g.get("text", "")
        if t.count("⟦") != t.count("⟧") or len(NOTE_RE.findall(t)) != t.count("⟦"):
            return f"第 {i} 条把脚注标记 ⟦nK⟧ 拆开了（标记必须整体留在一条里）"
    return None


def with_notes(task, text):
    """占位符 ⟦nK⟧ → {{note|脚注}}。"""
    notes = task.get("notes", {})
    return NOTE_RE.sub(lambda m: "{{note|" + notes.get(m.group(1), "") + "}}", text)


def side_records(task, groups):
    """不上传的内容：缅译多出的文字（n=0）、无译文的巴利句（none）。"""
    out, k = [], 0
    for g in groups:
        n = g.get("n", 1)
        if n == 0:
            out.append({"kind": "extra_mm", "cs_para": task["cs_para"],
                        "text": with_notes(task, g["text"].strip())})
        elif g.get("none"):
            seg = task["pali"][k:k + n]
            out.append({"kind": "no_translation", "cs_para": task["cs_para"],
                        "para": seg[0]["para"], "ws": seg[0]["ws"], "we": seg[-1]["we"],
                        "pali": " ".join(s["text"] for s in seg)})
        k += n
    return out


def validate(task, groups):
    """校验一个任务的对齐结果 → (记录列表, 错误说明)。错误说明为 None 即通过。"""
    if not isinstance(groups, list) or not groups:
        return None, "align 不是非空数组"
    err = check_groups(task, groups)
    if err:
        return None, err

    book = task.get("pali_book", 213)
    rows, k = [], 0
    for g in groups:
        n = g.get("n", 1)
        seg = task["pali"][k:k + n]
        k += n
        if n == 0 or g.get("none"):
            continue
        # 缅文长句常盖住多个 wikipali 段——这是正常现象，切在哪由 LLM 决定。
        # 坐标不能跨段：译文归到**起始段**，其余段落记进 skipped_paras（那些段没有译文）。
        # 本校验不因此打回——只负责「字符是否一致」。
        # 跨两本巴利书的任务（本生注第 5 册）：句子自带 book
        at = lambda s: (s.get("book", book), s["para"])
        skipped = sorted({s["para"] for s in seg if at(s) != at(seg[0])})
        if skipped:
            seg = [s for s in seg if at(s) == at(seg[0])]
        rows.append({"book": seg[0].get("book", book), "para": seg[0]["para"],
                     "word_start": seg[0]["ws"], "word_end": seg[-1]["we"],
                     "pali": " ".join(s["text"] for s in seg),
                     "text": with_notes(task, g["text"].strip()),
                     "src": {"table": "my_tipi", "book": task["src_book"],
                             "cs_para": task["cs_para"]},
                     "n_pali": len(seg)}
                    | ({"note": g["note"]} if g.get("note") else {})
                    | ({"skipped_paras": skipped} if skipped else {}))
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
