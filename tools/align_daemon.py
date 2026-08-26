#!/usr/bin/env python3
"""逐句对齐守护进程：喂任务给 LLM，用 check_align 逐字校验，失败带 diff 重试。

规则（按用户要求）：
  · 对齐由 LLM 做语义判断，直接给出每句缅文全文，**不得改变语序、不得删字**；
    只有缅译语序与巴利不一致（或缅译压缩/缺文）时才允许把相邻巴利句并成一组；
    无法对齐的文字一律并入相邻句，不得留空。
  · 校验不过 → 把 difflib 的差异结果回灌给 LLM 重改，**最多 3 次**；
    仍不过就记录到 failures.jsonl，跳到下一个任务。
  · 撞配额/限流 → 等 30 分钟再重试同一个任务（不计入 3 次重试）。
  · 断点续跑：已完成/已记错的任务从输出文件读回，不重做。

参照 thai-tipitaka/tools/align_daemon.py 改写。
LLM 调用默认为 `claude -p`，可用 --llm 换成任意「读 stdin、stdout 出文本」的命令
（测试时可用 mock 脚本）。
"""
import argparse, json, os, re, shlex, subprocess, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from check_align import validate  # noqa: E402

QUOTA = re.compile(r"rate.?limit|quota|429|overloaded|529|usage limit|weekly limit|"
                   r"monthly limit|resource_exhausted|hit your .*limit", re.I)
TRANSPORT = re.compile(r"TRANSPORT|ECONN|ETIMEDOUT|ECONNRESET|network|socket|"
                       r"fetch failed|502|503|504|connection", re.I)
WAIT = 1800          # 撞配额等 30 分钟
WAIT_NET = 60        # 网络瞬时错误等 1 分钟
MAX_FIX = 3          # 纠错重试次数
MAX_NET = 10         # 连续网络重试上限（超过按一次失败计）

PROMPT = """你在做巴利三藏（缅甸第六结集版）与缅译的逐句对齐。

下面给出同一段落（cs_para）的【巴利原句】（已编号，[段号] 是 wikipali 段落号）
和【缅译原文】。请把缅译按语义切成若干条，与巴利句一一对应。

硬性要求：
1. **绝对不许改动缅译的任何一个字，也不许改变语序**。你只是在原文上划分界线，
   把它切成连续的片段；所有片段按顺序拼起来必须与【缅译原文】完全相同。
2. 每条给 `n` = 该条译文覆盖几个巴利句。默认 n=1（逐句对应）。
   **只有当缅译的语序与巴利不同、或缅译压缩/省略了若干巴利句，导致无法逐句切开时**，
   才允许 n>1 把相邻的几个巴利句并成一组。所有 n 相加必须等于巴利句总数。
3. 一条译文不能跨段落：合并只能发生在同一个段号 [xxx] 内部。
4. 某句巴利在缅译里没有对应文字时，把它并入**下一条**（n+1），
   任何条目都不得是空文本。
5. 缅文块之间的换行可以当作空格处理，但字本身一个都不能少。

只输出 JSON，不要任何解释、不要 markdown 代码块：
{"align":[{"n":1,"text":"…"},{"n":2,"text":"…"}]}

【巴利原句】
%(pali)s

【缅译原文】
%(mm)s
"""

FIX = """上一次的对齐没通过逐字校验。错误如下：

%(err)s

请修正后重新输出完整的 JSON（同样的格式，包含全部条目）。
记住：一个字都不能改、语序不能变，拼接起来必须与【缅译原文】完全一致。
"""


def call_llm(cmd, prompt, timeout=900):
    """调 LLM 命令（prompt 走 stdin）。返回 (文本, 状态)，状态 ∈ ok/quota/transport。"""
    try:
        r = subprocess.run(cmd, input=prompt, capture_output=True,
                           text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return "", "transport"
    out = (r.stdout or "") + (r.stderr or "")
    if r.returncode != 0 or not r.stdout.strip():
        if QUOTA.search(out):
            return out, "quota"
        if TRANSPORT.search(out):
            return out, "transport"
        return out, "ok"
    return r.stdout, "ok"


def parse(text):
    """从模型输出里抠出 align 数组。"""
    t = text.strip()
    t = re.sub(r"^```(?:json)?|```$", "", t, flags=re.M).strip()
    i, j = t.find("{"), t.rfind("}")
    if i < 0 or j < 0:
        return None
    try:
        d = json.loads(t[i:j + 1])
    except json.JSONDecodeError:
        return None
    return d.get("align")


def fmt_task(t):
    pali = "\n".join(f"{i+1}. [{s['para']}] {s['text']}"
                     for i, s in enumerate(t["pali"]))
    return PROMPT % {"pali": pali, "mm": t["mm"]}


def main(a):
    tasks = [json.loads(l) for l in open(a.tasks)]
    done = set()
    for p in (a.out, a.failures):
        if os.path.exists(p):
            for l in open(p):
                done.add(json.loads(l)["cs_para"])

    todo = [t for t in tasks if t["cs_para"] not in done]
    log(f"任务 {len(tasks)}，已完成/已记错 {len(done)}，本轮待做 {len(todo)}")

    for k, t in enumerate(todo, 1):
        key = t["cs_para"]
        log(f"[{k}/{len(todo)}] cs_para {key}  段 {t['paras'][0]}–{t['paras'][-1]}  "
            f"{t['n_sent']} 句 / {len(t['mm'])} 字")
        prompt, groups, err = fmt_task(t), None, "未取得模型输出"
        for attempt in range(1, MAX_FIX + 1):
            net = 0
            while True:                      # 配额/网络问题不计入重试次数
                text, status = call_llm(a.llm, prompt)
                if status == "quota":
                    log(f"    撞配额，等 {WAIT//60} 分钟后重试")
                    time.sleep(WAIT)
                    continue
                if status == "transport":
                    net += 1
                    if net > MAX_NET:
                        err = "连续网络错误：" + text.strip()[:200]
                        break
                    log(f"    网络错误，等 {WAIT_NET}s 后重试（{net}/{MAX_NET}）")
                    time.sleep(WAIT_NET)
                    continue
                break
            if net > MAX_NET:
                log(f"    ✗ 第 {attempt} 次未过：{err[:60]}")
                prompt = fmt_task(t) + "\n\n" + FIX % {"err": err}
                continue
            groups = parse(text)
            if groups is None:
                err = "模型输出不是合法 JSON：" + text.strip()[:300]
            else:
                rows, err = validate(t, groups)
                if err is None:
                    with open(a.out, "a") as f:
                        f.write(json.dumps({"cs_para": key, "align": groups},
                                           ensure_ascii=False) + "\n")
                    with open(a.rows, "a") as f:
                        for r in rows:
                            f.write(json.dumps(r, ensure_ascii=False) + "\n")
                    log(f"    ✓ 第 {attempt} 次通过，{len(rows)} 条")
                    break
            log(f"    ✗ 第 {attempt} 次未过：{err.splitlines()[0][:80]}")
            prompt = fmt_task(t) + "\n\n" + FIX % {"err": err}
        else:
            with open(a.failures, "a") as f:
                f.write(json.dumps({"cs_para": key, "paras": t["paras"],
                                    "n_sent": t["n_sent"], "error": err,
                                    "last_align": groups}, ensure_ascii=False) + "\n")
            log(f"    ！{MAX_FIX} 次仍未过，记入 {a.failures}，跳过")
    log("全部结束")


def log(m):
    print(f"{time.strftime('%m-%d %H:%M:%S')} {m}", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--tasks", default="data/tasks/01_vinaya_01.jsonl")
    ap.add_argument("--out", default="data/align-llm/01_vinaya_01-align.jsonl")
    ap.add_argument("--rows", default="data/aligned/01_vinaya_01.jsonl")
    ap.add_argument("--failures", default="data/align-llm/failures.jsonl")
    ap.add_argument("--model", default="sonnet")
    ap.add_argument("--llm", default=None,
                    help="LLM 命令（prompt 走 stdin）。默认 claude -p --model <model>")
    a = ap.parse_args()
    a.llm = (shlex.split(a.llm) if a.llm
             else ["claude", "-p", "--model", a.model, "--output-format", "text"])
    for p in (a.out, a.rows, a.failures):
        os.makedirs(os.path.dirname(p), exist_ok=True)
    main(a)
