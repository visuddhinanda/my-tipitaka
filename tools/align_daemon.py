#!/usr/bin/env python3
"""逐句对齐守护进程：喂任务给 LLM，用 check_align 逐字校验，失败带 diff 重试。

规则（按用户要求）：
  · 对齐由 LLM 做语义判断，直接给出每句缅文全文，**不得改变语序、不得删字**；
    只有缅译语序与巴利不一致（或缅译压缩/缺文）时才允许把相邻巴利句并成一组；
    无法对齐的文字一律并入相邻句，不得留空。切在哪里由 LLM 决定，
    缅文长句跨多个巴利段是正常现象；校验只负责字符一致，不因跨段打回。
  · 校验不过 → 用独立修正提示词（以校验报告为中心）回灌给 LLM 重改，
    **最多 3 次**，且只要求输出被修正的条目（按序号合并回上一版）；
    3 次仍不过 → 写 per-cs_para diff 文件（含 last_align），记入进度文件，**继续下一个任务**。
  · 撞配额/限流 → 等 30 分钟再重试同一个任务（不计入 3 次重试）。
  · 任务列表文件（--progress）：包含全部 cs_para 的状态（pending/ok/failed）、
    尝试次数与错误摘要；崩溃后重跑同一命令即可 resume（跳过 ok/failed，
    --retry-failed 可重做 failed）。
  · 逐 cs_para 循环，每个 cs_para 都向 stdio 打一行状态，便于监控。

用法：
    python3 tools/align_daemon.py --tasks data/tasks/01_vinaya_01.jsonl           # 全书
    python3 tools/align_daemon.py --tasks … --cs 332                               # 单个 cs_para
    python3 tools/align_daemon.py --tasks … --lo 1 --hi 100                        # 区间
缺省输出按任务里的 src_book 推导（不写死书名）：
    --out      data/align-llm/<book>-align.jsonl（对齐留档）
    --rows     data/aligned/<book>.jsonl（上传行）
    --progress data/progress/<book>.jsonl（任务列表 + 状态）
    --diff-dir data/diff/<book>/（失败 diff：<cs_para>.md）
    --failures data/align-llm/failures.jsonl（失败汇总，各书共用）

对话 agent 模式（不调任何 LLM 接口，由当前对话里的 agent 自己写对齐）：
    python3 tools/align_daemon.py --tasks … --next                  # 打印下一个任务的提示词
    python3 tools/align_daemon.py --tasks … --cs 332 --submit ans.json  # 交答案（- = stdin）
  校验、落盘、3 次上限与守护进程相同；不过时打印修正提示词，答案可只交 fix。
  未过的中间状态存 tmp/agent/<book>/<cs_para>.json，中断后再 --next 会接着出修正提示词。
  重做已通过的段：加 --redo（须配 --cs）。以现有对齐为基线，可只交 fix；通过后替换该段的
  留档与上传行，3 次不过则保留原结果。--redo 会整体重写输出文件，不要与其他 worker 并行。

LLM 调用默认为 `claude -p`，可用 --llm 换成任意「读 stdin、stdout 出文本」的命令。
"""
import argparse, json, os, re, shlex, subprocess, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from check_align import validate, side_records  # noqa: E402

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
   一条缅文长句跨越多个巴利段落是正常现象，切在哪里由你判断。
3. 巴利有、缅译**整句没译**的（常见如品末摄颂 uddāna、偈后的词注），给一条
   {"n":k,"none":true}（不带 text），表示这 k 句巴利没有译文。
   只是缅译压缩、意思在别的条目里的，不算没译，照规则 2 并组。
4. 缅译有、巴利**完全没有**对应的文字（译者加的提要、说明，巴利本没有的整段经文），
   给一条 {"n":0,"text":"…"}。只用于确实没有巴利对应的内容，不要拿它处理语序差异。
   除 none 条以外，任何条目都不得是空文本。
5. 缅文块之间的换行可以当作空格处理，但字本身一个都不能少。
6. 形如 ⟦n12⟧ 的是脚注标记，原样保留在它所在的那条里，不要拆开。

只输出 JSON，不要任何解释、不要 markdown 代码块：
{"align":[{"n":1,"text":"…"},{"n":2,"text":"…"},{"n":1,"none":true}]}

【巴利原句】
%(pali)s

【缅译原文】
%(mm)s
"""

FIX = """你在修正一段巴利三藏（缅甸第六结集版）缅译逐句对齐的结果。

上一轮已经给出完整对齐，但没有通过逐字校验。请**按照下面的校验报告修正**，
只输出需要修正的条目，其余条目保持原样、不要重复输出。

【校验报告】
%(err)s

【当前对齐】（共 %(total)d 条，序号从 1 起；报告里的「第 N 条译文」即此处的序号）
%(entries)s

【缅译原文】（修正后全部条目按序拼接、去空白后必须与它完全相同）
%(mm)s

【巴利原句】（每条 `n` = 覆盖几个巴利句；句数对不上或需要拆/并时参考）
%(pali)s

只输出 JSON，不要任何解释、不要 markdown 代码块：
{"fix":[{"from":i,"to":j,"align":[{"n":1,"text":"…"},…]}]}
i、j 是【当前对齐】的条目序号（从 1 起，闭区间）；align 是替换第 i–j 条的新条目列表：
把第 i 条拆开 → from=i,to=i,align=[多条]；把第 i–j 条合并 → from=i,to=j,align=[一条]。
硬约束：一个字都不能改、语序不能变；除 {"n":k,"none":true}（巴利整句没译）外不得有空文本；
{"n":0,"text":"…"} 只用于巴利完全没有对应的缅文；⟦nK⟧ 脚注标记不能拆开。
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
    # 成功时把适配器打出的用量行（usage: …）转发到本进程 stderr → worker 日志，
    # 便于监控 token 成本；其余 stderr（如推理流）不转发。
    for line in (r.stderr or "").splitlines():
        if "usage:" in line:
            print(line, file=sys.stderr, flush=True)
    return r.stdout, "ok"


def parse(text):
    """从模型输出里抠出 JSON 对象（dict）。"""
    t = text.strip()
    t = re.sub(r"^```(?:json)?|```$", "", t, flags=re.M).strip()
    i, j = t.find("{"), t.rfind("}")
    if i < 0 or j < 0:
        return None
    try:
        d = json.loads(t[i:j + 1])
    except json.JSONDecodeError:
        return None
    return d if isinstance(d, dict) else None


def apply_fix(prev, fixes):
    """把 {"fix":[{"from":i,"to":j,"align":[...]},…]} 合并回上一版对齐。

    i、j 是上一版的 1-based 条目序号（闭区间），用 align 替换 prev[i-1:j]。
    要求各区间按 from 升序且互不重叠；格式不对返回 None。
    """
    if not isinstance(fixes, list) or not fixes:
        return None
    out = list(prev)
    last_to = 0
    shift = 0        # 前面的替换使条数变化，后面的序号要补上这个偏移
    try:
        for fx in sorted(fixes, key=lambda f: int(f["from"])):
            i = int(fx["from"])
            j = int(fx["to"])
            seg = fx["align"]
            if not (last_to < i <= j <= len(prev)) or not isinstance(seg, list) or not seg:
                return None
            out[i - 1 + shift:j + shift] = seg
            shift += len(seg) - (j - i + 1)
            last_to = j
    except (KeyError, TypeError, ValueError):
        return None
    return out


def take_answer(task, groups, d):
    """处理一轮模型输出。返回 (新 groups, rows, err)；err 为 None 即通过。

    - 输出带 align：当作完整对齐（首轮或模型重出全量），整体替换；
    - 输出带 fix：只修正指定条目，合并进上一版 groups；
    - 都没有：报错。
    """
    if d.get("align") is not None:
        g = d["align"]
        if not isinstance(g, list) or not g:
            return g, None, "align 不是非空数组"
        rows, err = validate(task, g)
        return g, rows, err
    if d.get("fix") is not None:
        if not isinstance(groups, list):
            return groups, None, "只输出了修正条目，但此前没有可合并的完整对齐"
        g = apply_fix(groups, d["fix"])
        if g is None:
            return groups, None, "修正条目格式不对：from/to 越界、重叠或 align 为空"
        rows, err = validate(task, g)
        return g, rows, err
    return groups, None, "输出里既没有 align 也没有 fix"


def fmt_pali(t):
    return "\n".join(f"{i+1}. [{s['para']}] {s['text']}"
                     for i, s in enumerate(t["pali"]))


def fmt_task(t):
    return PROMPT % {"pali": fmt_pali(t), "mm": t["mm"]}


def next_prompt(t, groups, err):
    """下一轮的提示词。

    首次对齐用对齐提示词；修正轮用**独立的修正提示词**（以校验报告为中心，
    带当前对齐条目与原文，指导模型按 diff 结果修正），不再拼接对齐提示词。
    没有可合并的基线（groups 为空）时退回对齐提示词，要求重新给出完整对齐。
    """
    if groups is None:
        return fmt_task(t)
    entries = "\n".join(f"{i}. [n={g.get('n', 1)}{' none' if g.get('none') else ''}] "
                        f"{g.get('text', '')}"
                        for i, g in enumerate(groups, 1))
    return FIX % {
        "err": err,
        "total": len(groups),
        "entries": entries,
        "mm": t["mm"],
        "pali": fmt_pali(t),
    }


# ── 任务列表（进度）与 diff 文件 ───────────────────────────────────────────

def load_progress(path):
    """读进度文件 → {cs_para: 最后一条记录}（追加式，最后一行为准）。"""
    rec = {}
    if os.path.exists(path):
        for l in open(path, encoding="utf-8"):
            try:
                d = json.loads(l)
            except ValueError:
                continue
            if isinstance(d, dict) and d.get("cs_para") is not None:
                rec[d["cs_para"]] = d
    return rec


def init_progress(path, tasks, out_path):
    """进度文件不存在时生成任务列表：全部 cs_para + 状态。

    已在对齐留档（out）里出现过的 cs_para 直接记 ok，保证老数据也能 resume。
    """
    if os.path.exists(path):
        return
    done = set()
    if out_path and os.path.exists(out_path):
        for l in open(out_path, encoding="utf-8"):
            try:
                done.add(json.loads(l)["cs_para"])
            except (ValueError, KeyError):
                pass
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        for t in tasks:
            st = "ok" if t["cs_para"] in done else "pending"
            f.write(json.dumps({"cs_para": t["cs_para"], "status": st, "attempts": 0},
                               ensure_ascii=False) + "\n")


def append_progress(path, rec):
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def write_diff(diff_dir, book, t, err, groups, attempts):
    """3 次失败后写 per-cs_para diff 文件（html 文件名目录 / cs_para 文件名）。

    内容：错误（含 difflib 报告）、last_align、缅译原文、巴利原句——
    供后续人工修正，即使失败结果也不丢。
    """
    os.makedirs(diff_dir, exist_ok=True)
    p = os.path.join(diff_dir, f"{t['cs_para']}.md")
    with open(p, "w", encoding="utf-8") as f:
        f.write(f"# cs_para {t['cs_para']} 对齐失败（{book}）\n\n")
        f.write(f"- 段：{t['paras'][0]}–{t['paras'][-1]}（{len(t['paras'])} 段）\n")
        f.write(f"- 巴利句数：{t['n_sent']}　缅文字数：{len(t['mm'])}\n")
        f.write(f"- 尝试：{attempts} 次仍未过\n\n")
        f.write("## 错误\n\n```\n" + err + "\n```\n\n")
        f.write("## 最后对齐（last_align，人工修正时以此为基础）\n\n```json\n"
                + json.dumps(groups if groups else [], ensure_ascii=False, indent=1)
                + "\n```\n\n")
        f.write("## 缅译原文\n\n```\n" + t["mm"] + "\n```\n\n")
        f.write("## 巴利原句\n\n```\n" + fmt_pali(t) + "\n```\n")
    return p


def select_tasks(tasks, cs, lo, hi):
    """按 --cs / --lo --hi 筛任务；都不给 = 全部。"""
    out = []
    for t in tasks:
        n = t["cs_para"]
        if cs is not None and n != cs:
            continue
        if lo is not None and n < lo:
            continue
        if hi is not None and n > hi:
            continue
        out.append(t)
    return out


def side_path(a):
    return a.out.replace("-align.jsonl", "-side.jsonl")


def save_ok(a, key, groups, rows, attempt, task=None):
    """通过：写对齐留档、上传行、进度；不上传的内容（无译文/缅译多出）另存 -side。"""
    if task is not None:
        side = side_records(task, groups)
        if side:
            with open(side_path(a), "a", encoding="utf-8") as f:
                for r in side:
                    f.write(json.dumps(r, ensure_ascii=False) + "\n")
    with open(a.out, "a", encoding="utf-8") as f:
        f.write(json.dumps({"cs_para": key, "align": groups},
                           ensure_ascii=False) + "\n")
    with open(a.rows, "a", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    append_progress(a.progress, {"cs_para": key, "status": "ok", "attempts": attempt})


def rewrite_without(path, drop):
    """去掉 drop(记录) 为真的行，先写临时文件再原子替换。"""
    with open(path, encoding="utf-8") as f:
        keep = [l for l in f if l.strip() and not drop(json.loads(l))]
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        f.writelines(keep)
    os.replace(path + ".tmp", path)


def drop_saved(a, key, merged=()):
    """重做通过后、写新结果前：删掉该段（及并入该任务的段）旧的留档与上传行。"""
    keys = {key, *merged}
    rewrite_without(a.out, lambda d: d["cs_para"] in keys)
    rewrite_without(a.rows, lambda d: d["src"]["cs_para"] in keys)
    if os.path.exists(side_path(a)):
        rewrite_without(side_path(a), lambda d: d["cs_para"] in keys)


def load_saved_align(a, key, merged=()):
    """取该段已入库的对齐（重做的基线）；并段任务按段序拼接各段的对齐。"""
    got = {}
    with open(a.out, encoding="utf-8") as f:
        for l in f:
            d = json.loads(l)
            if d["cs_para"] in (key, *merged):
                got[d["cs_para"]] = d["align"]
    if key not in got:
        return None
    return [g for k in (key, *merged) for g in got.get(k, [])]


def save_failed(a, book, t, err, groups):
    """MAX_FIX 次未过：写 diff 文件、进度、失败汇总。返回 diff 路径。"""
    p = write_diff(a.diff_dir, book, t, err, groups, MAX_FIX)
    append_progress(a.progress,
                    {"cs_para": t["cs_para"], "status": "failed", "attempts": MAX_FIX,
                     "error": err.splitlines()[0][:200], "diff": p})
    with open(a.failures, "a", encoding="utf-8") as f:
        f.write(json.dumps({"cs_para": t["cs_para"], "paras": t["paras"],
                            "n_sent": t["n_sent"], "error": err,
                            "last_align": groups}, ensure_ascii=False) + "\n")
    return p


# ── 对话 agent 模式 ───────────────────────────────────────────────────────

def agent_state_path(book, key):
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(root, "tmp", "agent", book, f"{key}.json")


def load_agent_state(a, book, key, merged=()):
    try:
        with open(agent_state_path(book, key), encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        pass
    if a.redo:
        return {"attempts": 0, "groups": load_saved_align(a, key, merged),
                "err": "（重做已通过的段：下面是现有对齐，请检查语义配对并改正）"}
    return {"attempts": 0, "groups": None, "err": None}


def agent_next(a, book, t):
    """打印一个任务的提示词；有未过的上一版（或重做的现有对齐）时打印修正提示词。"""
    st = load_agent_state(a, book, t["cs_para"], t.get("merged", ()))
    log(f"cs_para {t['cs_para']}  段 {t['paras'][0]}–{t['paras'][-1]}  {t['n_sent']} 句 / "
        f"{len(t['mm'])} 字  已试 {st['attempts']}/{MAX_FIX}")
    print(next_prompt(t, st["groups"], st["err"]))
    return 0


def agent_submit(a, book, t):
    """校验 agent 交来的答案：过则入库，不过则打印修正提示词，满 MAX_FIX 次记 failed。"""
    key = t["cs_para"]
    if a.submit == "-":
        text = sys.stdin.read()
    else:
        with open(a.submit, encoding="utf-8") as f:
            text = f.read()
    d = parse(text)
    if d is None:                        # 文件格式问题，不计次
        log("答案不是合法 JSON 对象，未计次")
        return 2
    path = agent_state_path(book, key)
    st = load_agent_state(a, book, key, t.get("merged", ()))
    attempt = st["attempts"] + 1
    groups, rows, err = take_answer(t, st["groups"], d)
    if err is None:
        if a.redo or t.get("merged"):    # 重出任务后被本任务取代的旧键，结果一并删掉
            drop_saved(a, key, t.get("merged", ()))
        save_ok(a, key, groups, rows, attempt, t)
        nn = sum(g.get("n", 1) for g in groups if g.get("none"))
        nx = sum(len(g["text"]) for g in groups if g.get("n", 1) == 0)
        log(f"✓ cs_para {key} 第 {attempt} 次通过，{len(rows)} 条"
            + (f"；无译文 {nn} 句" if nn else "") + (f"；缅译多出 {nx} 字" if nx else ""))
        if os.path.exists(path):
            os.remove(path)
        return 0
    if not isinstance(groups, list):     # 这次的答案没法用，保留上一版作基线
        groups = st["groups"]
    log(f"✗ cs_para {key} 第 {attempt} 次未过：{err.splitlines()[0][:80]}")
    if attempt >= MAX_FIX and a.redo:
        if os.path.exists(path):
            os.remove(path)
        log(f"！{MAX_FIX} 次仍未过：保留原来的结果")
        return 1
    if attempt >= MAX_FIX:
        p = save_failed(a, book, t, err, groups)
        if os.path.exists(path):
            os.remove(path)
        log(f"！{MAX_FIX} 次仍未过：diff 已写 {p}")
        return 1
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"attempts": attempt, "groups": groups, "err": err}, f, ensure_ascii=False)
    print(next_prompt(t, groups, err))
    return 1


# ── 主循环 ────────────────────────────────────────────────────────────────

def main(a):
    tasks = [json.loads(l) for l in open(a.tasks, encoding="utf-8")]
    if not tasks:
        log("任务文件为空。")
        return 2
    book = tasks[0].get("src_book") or "book"

    # 缺省路径按书名推导，不写死（显式参数覆盖）
    a.out = a.out or f"data/align-llm/{book}-align.jsonl"
    a.rows = a.rows or f"data/aligned/{book}.jsonl"
    a.progress = a.progress or f"data/progress/{book}.jsonl"
    a.diff_dir = a.diff_dir or f"data/diff/{book}"
    a.failures = a.failures or "data/align-llm/failures.jsonl"

    init_progress(a.progress, tasks, a.out)
    state = load_progress(a.progress)
    selected = select_tasks(tasks, a.cs, a.lo, a.hi)

    todo, skip = [], 0
    for t in selected:
        st = state.get(t["cs_para"])
        if st and st.get("status") == "ok" and not a.redo:
            skip += 1
        elif a.redo and not (st and st.get("status") == "ok"):
            skip += 1        # --redo 只处理已通过的段
        elif st and st.get("status") == "failed" and not a.retry_failed:
            skip += 1
        else:
            todo.append(t)

    rng = (f"cs_para {a.cs}" if a.cs is not None
           else f"cs_para {a.lo or min(t['cs_para'] for t in tasks)}–{a.hi or max(t['cs_para'] for t in tasks)}")
    log(f"任务列表 {a.progress}：全书 {len(tasks)} 个 cs_para；本轮 {rng} 选 {len(selected)} 个，"
        f"已完成跳过 {skip} 个，待做 {len(todo)} 个")
    if not todo:
        log("没有待做的任务。")
        return 0

    if a.next:
        return agent_next(a, book, todo[0])
    if a.submit:
        return agent_submit(a, book, todo[0])

    for k, t in enumerate(todo, 1):
        key = t["cs_para"]
        log(f"[{k}/{len(todo)}] ▶ cs_para {key}  段 {t['paras'][0]}–{t['paras'][-1]}  "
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
                prompt = next_prompt(t, groups, err)
                continue
            d = parse(text)
            if d is None:
                err = "模型输出不是合法 JSON：" + text.strip()[:300]
            else:
                groups, rows, err = take_answer(t, groups, d)
                if err is None:
                    save_ok(a, key, groups, rows, attempt, t)
                    log(f"    ✓ 第 {attempt} 次通过，{len(rows)} 条")
                    break
            log(f"    ✗ 第 {attempt} 次未过：{err.splitlines()[0][:80]}")
            prompt = next_prompt(t, groups, err)
        else:
            # 3 次失败：写 diff 文件 + 进度 + 汇总，然后继续，绝不卡住
            p = save_failed(a, book, t, err, groups)
            log(f"    ！{MAX_FIX} 次仍未过：diff 已写 {p}（继续下一个）")
    log("全部结束")


def log(m):
    print(f"{time.strftime('%m-%d %H:%M:%S')} {m}", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--tasks", required=True, help="任务列表 data/tasks/<book>.jsonl")
    ap.add_argument("--cs", type=int, help="只做这一个 cs_para")
    ap.add_argument("--lo", type=int, help="cs_para 起始（含）")
    ap.add_argument("--hi", type=int, help="cs_para 结束（含）")
    ap.add_argument("--out", default=None, help="对齐留档，缺省 data/align-llm/<book>-align.jsonl")
    ap.add_argument("--rows", default=None, help="上传行，缺省 data/aligned/<book>.jsonl")
    ap.add_argument("--progress", default=None, help="任务列表+状态，缺省 data/progress/<book>.jsonl")
    ap.add_argument("--diff-dir", default=None, help="失败 diff 目录，缺省 data/diff/<book>/")
    ap.add_argument("--failures", default=None, help="失败汇总，缺省 data/align-llm/failures.jsonl")
    ap.add_argument("--retry-failed", action="store_true", help="重做状态为 failed 的 cs_para")
    ap.add_argument("--redo", action="store_true",
                    help="重做已通过的段（配 --cs 与 --next/--submit；不要与其他 worker 并行）")
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--next", action="store_true", help="打印下一个待做任务的提示词（对话 agent 模式）")
    mode.add_argument("--submit", metavar="FILE", help="提交对话 agent 的答案 JSON（- = stdin），须配 --cs")
    ap.add_argument("--model", default="sonnet")
    ap.add_argument("--llm", default=None,
                    help="LLM 命令（prompt 走 stdin）。默认 claude -p --model <model>")
    a = ap.parse_args()
    if a.submit and a.cs is None:
        ap.error("--submit 必须配 --cs")
    if a.redo and (a.cs is None or not (a.next or a.submit)):
        ap.error("--redo 必须配 --cs 和 --next/--submit")
    a.llm = (shlex.split(a.llm) if a.llm
             else ["claude", "-p", "--model", a.model, "--output-format", "text"])
    sys.exit(main(a))
