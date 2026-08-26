#!/usr/bin/env python3
"""抓取 wikipali 某书全部段落的巴利原文句子，缓存成 JSONL（可断点续抓）。

每行一句：{"book":213,"para":5,"ws":2,"we":22,"text":"…","marks":[["T",1,1],…]}
`marks` 是 CST 内嵌的版本页码（T=สยามรัฐ, P=PTS, M=缅甸, V=VRI），
形如 <code>T1.1</code> → ("T", 册, 页)。

用法：
    python3 tools/fetch_book.py <book> <start_para> <end_para> \
        --out data/wikipali/<book>.jsonl \
        [--paras data/wikipali/<book>-paras.json]

--paras 另把整书段目录（wikipali paras 输出，含 cs_para 映射）落盘。
参照 thai-tipitaka/tools/fetch_book.py 改写。
"""
import argparse, glob, json, os, re, shutil, subprocess, sys

CODE = re.compile(r"<code>([A-Za-z])(\d+)\.(\d+)</code>")
TAG = re.compile(r"<[^>]+>")


def find_wp():
    wp = os.environ.get("WIKIPALI") or shutil.which("wikipali")
    if wp:
        return wp
    cands = sorted(glob.glob(
        "/mnt/visuddhinanda/.claude/plugins/cache/wikipali/wikipali/*/bin/wikipali"))
    if not cands:
        raise SystemExit("找不到 wikipali CLI，可用环境变量 WIKIPALI 指定")
    return cands[-1]


def parse(html):
    marks = [(m.group(1), int(m.group(2)), int(m.group(3))) for m in CODE.finditer(html)]
    text = TAG.sub("", CODE.sub("", html))
    return re.sub(r"\s+", " ", text).strip(), marks


def run(wp, coords):
    # 不带 --limit 时 API 默认每批只回 200 句并**静默截断**——必须显式给大值
    r = subprocess.run([wp, "get", "--json", "--limit", "5000"] + coords,
                       capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr[:800])
    return json.loads(r.stdout)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("book", type=int)
    ap.add_argument("start", type=int)
    ap.add_argument("end", type=int)
    ap.add_argument("--out", required=True)
    ap.add_argument("--paras")
    ap.add_argument("--batch", type=int, default=25)
    a = ap.parse_args()
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    wp = find_wp()
    print(f"wikipali CLI: {wp}")

    if a.paras:
        r = subprocess.run([wp, "paras", f"{a.book}:{a.start}", "--json"],
                           capture_output=True, text=True)
        if r.returncode != 0:
            raise SystemExit(r.stderr[:800])
        d = json.loads(r.stdout)
        os.makedirs(os.path.dirname(a.paras) or ".", exist_ok=True)
        json.dump(d, open(a.paras, "w"), ensure_ascii=False, indent=1)
        print(f"{a.paras}: {len(d)} 段")

    done = set()
    if os.path.exists(a.out):
        done = {json.loads(l)["para"] for l in open(a.out)}
    todo = [p for p in range(a.start, a.end + 1) if p not in done]
    print(f"待抓 {len(todo)} 段（已有 {len(done)} 段）", flush=True)

    with open(a.out, "a") as f:
        for i in range(0, len(todo), a.batch):
            chunk = todo[i:i + a.batch]
            for rec in run(wp, [f"{a.book}:{p}" for p in chunk]):
                text, marks = parse(rec.get("content") or "")
                f.write(json.dumps({"book": rec["book"], "para": rec["paragraph"],
                                    "ws": rec["word_start"], "we": rec["word_end"],
                                    "text": text, "marks": marks},
                                   ensure_ascii=False) + "\n")
            f.flush()
            if i % (a.batch * 10) == 0:
                print(f"  …{chunk[-1]}", flush=True)

    # 收尾核对：已有段 + 本轮段 是否全覆盖（防静默截断）
    have = {json.loads(l)["para"] for l in open(a.out)}
    missing = sorted(set(range(a.start, a.end + 1)) - have)
    if missing:
        print(f"⚠ 仍缺 {len(missing)} 段：{missing[:20]}…（再跑一次补抓）",
              file=sys.stderr)
        sys.exit(1)
    print(f"完成 → {a.out}")
