#!/usr/bin/env python3
"""对齐输入：按 cs_para 生成「巴利句 + 缅文文本」任务包。

- 缅文侧：取 md 中该 cs_para 的全部块（排除 page 分页符与 h1-h4 标题），
  按原文顺序拼接成待切分文本。标题块不进逐句流（与旧逻辑一致）。
- 巴利侧：paras json 里 cs_para == N 的全部段（排除 level<100 的目录标题段），
  从 cst jsonl 取句，按 (para, ws) 排序。
- 一个 cs_para 可能对应多个 wikipali 段——LLM 需在这个区间内整体切分。

参照 thai-tipitaka/tools/make_tasks.py 改写。
"""
import argparse, io, json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from html2md import parse_md  # noqa: E402

# 缅译段号与巴利段界不一致处：(书, 段) → 该段开头 N 个正文块归到前一段。
# 04 的 ၄၂၅ 段号比巴利 425 早三个块（巴利 2530–2531 段仍属 424）。
MOVE_TO_PREV = {("01_vinaya_04", 425): 3}

# 缅译漏了段标（HTML 没有 paragraph span）的段：(书, 段) → (从该段第 N 个正文块起, 归入的段)。
# 05_anguttara_10 的「၂၀ဝ-၂၀၉။」块把 ၀ 误作字母 ဝ 且无段标，原并在 199 里，实为巴利 200。
SPLIT_PARA = {("05_anguttara_10", 199): (2, 200)}

# 段界错开、译文落在邻段的：(书, 段) → 与其后 k 段合成一个任务（键仍为该段，
# 任务带 "merged": [被并入的段]，align_daemon 重做通过时一并删掉这些段的旧结果）。
MERGE_NEXT = {
    ("02_digha_01", 254): 1, ("02_digha_01", 311): 1, ("02_digha_01", 330): 1,
    ("02_digha_01", 444): 1, ("02_digha_01", 493): 1,
    ("02_digha_02", 92): 1,
    ("03_majjhima_02", 337): 1,
    ("08_visuddhimagga_02", 129): 2,   # 缅译把 ၁၃၀ 误印 ၁၃၁，130 的译文落在 131 开头（130 本身已并入 129）
    ("08_visuddhimagga_02", 222): 1,   # 缅译段号 ၂၂၃ 放在 222 末句之前
    ("08_visuddhimagga_02", 236): 1,   # 同上，၂၃၇
}

# 巴利库 cs_para 错号：(巴利书, paragraph) → 正确的 cs_para
CS_FIX = {("65", 908): 591}    # 正文写「561.」，实为 591（位于 590 与 592 之间，缅译 ၅၉၁）

SKIP_KINDS = ("page", "h1", "h2", "h3", "h4")
SUP_LEFT_RE = re.compile(r"⁽[၀-၉]*⁾")
PAGE_MARK_RE = re.compile(r"\[[၀-၉]+[\])]†?\s*")

flat = lambda s: re.sub(r"\s+", "", s)
MYD = "၀၁၂၃၄၅၆၇၈၉"
NOTE_RE = re.compile(r"⟦n\d+⟧")


def my_num(k):
    return "".join(MYD[int(c)] for c in str(k))


def note_term(body):
    """脚注「词 = 解释」里的词（去空白）；没有「=」返回空串。"""
    if "=" not in body:
        return ""
    return flat(re.sub(r"(ဟူသည်|ဟူ၍)\s*$", "", body.split("=")[0]))


NOTE_HEAD = "မှတ်ချက်"
FOOT_NUM_RE = re.compile(r"^\s*([၀-၉]+)\s*[။.\-–−]\s*")


def anchor_notes(blocks):
    """脚注 → 正文占位符 ⟦nK⟧。

    HTML 的脚注成组排在页末（<p class="footnote">၁။ …，每组从 ၁ 编号），正文里的
    引用标记是紧贴在词后的缅文数字（မင်းကွန်း၁）。源文件的 `--` 分页符与脚注页
    并不对应，所以范围取「上一组脚注之后到本组之前」的正文（找不到再往前一组）。
    有「词 =」时先找标记前正好是该词的，找不到再只看序号；按页内序号依次往后找。找到就把数字换成
    占位符，对齐后再换成 {{note|…}}。返回 (notes{id: 文本}, unplaced[(cs, 原文)])。
    脚注块本身从正文流里去掉（kind 改为 note）。
    """
    noted = any(b[0] == "footnote" and b[1].strip() == NOTE_HEAD for b in blocks)
    scopes, cur, gid = [], [], []      # scopes[g] = 第 g 组脚注之前的正文块
    prev_foot = False
    for i, b in enumerate(blocks):
        if b[0] == "footnote":
            if not prev_foot:
                scopes.append(cur)
                cur = []
            gid.append((i, len(scopes) - 1))
            prev_foot = True
        elif b[0] == "text":
            cur.append(i)
            prev_foot = False
    group = dict(gid)
    # 注记体（清净道论等）：每组以「မှတ်ချက်」开头；组首没编号的块是上一页末条注记的续文
    prev_num = None
    for i, b in enumerate(blocks):
        if b[0] != "footnote":
            continue
        if b[1].strip() == NOTE_HEAD:
            b[0] = "note"
            continue
        if FOOT_NUM_RE.match(b[1]):
            prev_num = b
        elif prev_num is not None and noted:
            prev_num[1] = prev_num[1].rstrip() + " " + b[1].strip()
            b[0] = "note"
    notes, unplaced, nid = {}, [], 0
    last = {}                          # 组号 → 已用到的 (块序, 字位置)
    for i, b in enumerate(blocks):
        if b[0] != "footnote":
            continue
        b[0] = "note"
        m = FOOT_NUM_RE.match(b[1])
        body = b[1][m.end():].strip() if m else b[1].strip()
        term = note_term(body)
        done = False
        if m:
            pat = (re.compile("⁽" + m.group(1) + "⁾") if noted else
                   re.compile(r"(?<=[^\s၀-၉])" + m.group(1) + r"(?![၀-၉။])"))
            g0 = group[i]
            tries = [(g0, term), (g0 - 1, term)] + ([(g0, ""), (g0 - 1, "")] if term else [])
            for g, term in tries:
                if g < 0 or done:
                    continue
                start = last.get(g, (-1, -1))
                for j in scopes[g]:
                    if j < start[0]:
                        continue
                    t = blocks[j][1]
                    for mt in pat.finditer(t):
                        if (j, mt.start()) <= start:
                            continue
                        if term and not flat(t[:mt.start()]).endswith(term):
                            continue
                        # 「(၁)」形式：只认块末的（正文注号）；后面还有文字的是列表编号
                        if (t[:mt.start()].endswith("(") and t[mt.end():mt.end() + 1] == ")"
                                and t[mt.end() + 1:].strip()):
                            continue
                        nid += 1
                        key = f"n{nid}"
                        blocks[j][1] = t[:mt.start()] + f"⟦{key}⟧" + t[mt.end():]
                        notes[key] = body
                        last[g] = (j, mt.start())
                        done = True
                        break
                    if done:
                        break
        if not done:
            unplaced.append((b[2], b[1]))
    return notes, unplaced


# ── 顺序配对（--seq）────────────────────────────────────────────────────────
# 缅译段号与巴利 cs_para 不能逐号对应的书（段号按章/经重起、区间段号、并段、
# ဝ 误作 ၀……）：两边各自切成「单元」，按编号序列做最长公共子序列式配对。
#   巴利单元：按 paragraph 顺序，cs_para 一变就是新单元；目录标题段（level<8）是 H 单元。
#   缅文单元：md 的 @@ 段标处、h1-h4 标题处开新单元；编号取单元首块行首的缅文数字。
# 配上的一对开一个新组，没配上的单元并入前一组；再把小组按句数/字数打包成任务。
# 任务键（cs_para 字段）= 任务第一个巴利段的 paragraph 号（本书内唯一）。

LEAD_RE = re.compile(r"^\s*\(?([၀-၉ဝ]+)(?:\s*[-–]\s*([၀-၉ဝ]+))?\s*\)?(?:\s*\([၀-၉]+\))?\s*[။.]")

# 缅译段号整体错位处：(书, 缅译段号起点) → 该号起（到下一登记点前）都加上 delta。
NUM_SHIFT = {
    ("06_khuddaka_02", 417): -1,   # 缅译把 416 偈重复一次编作 417，其后都多 1
    ("06_khuddaka_05", 277): -1,   # 「၂၇၇-၂၇၈」实为巴利 276–277，其后都多 1
}

# 顺序配对后仍错开的一片：(书, 起始巴利 paragraph, 结束巴利 paragraph) → 这些巴利段所在的组
# 连同其间的缅文并成一组（任务边界落在片外）。
SEQ_MERGE = {
    ("05_anguttara_03", 256, 308),   # 缅译 ၃၇ 是巴利 36 的后半，၃၈ 含巴利 37–38
    ("07_abhidhamma_01", 1166, 1257),
    # 分别论问答品：缅文问句段编 N、答句段编 N+1，巴利 N+1、N+2 都是答句 → 巴利答句配到只有
    # 问句标题的缅文组，答句译文落在下一组。整段并起来，再用切点（data/tasks/<book>-cuts.json）切开
    ("07_abhidhamma_02", 68, 97),     # 色蕴二法以下缅文全展开（巴利 pe 略），译文落进受蕴组
    ("07_abhidhamma_02", 501, 543),
    ("07_abhidhamma_02", 579, 600),
    ("07_abhidhamma_02", 808, 828),
    ("07_abhidhamma_02", 860, 902),
    ("07_abhidhamma_02", 1925, 1943),   # 缅文 1925 尾几行属下一任务
    ("07_abhidhamma_02", 2802, 2848),   # 缅文 931 节在 2830 开头
    ("08_visuddhimagga_00", 175, 197),   # 缅译没有 Mahāyānikanayavicāraṇā 标题，该节译文并在前一节里  # 色品一法/二法/三法处缅译多一个标题，错开一个 H，到 586 才对上
}

# 顺序配对时缅文从哪个标题起算（之前是译者序言，不出题）
SEQ_START = {"08_visuddhimagga_00": ("h2", "ဝိသုဒ္ဓိမဂ်-နိဒါန်း")}

# 顺序配对时不当边界的缅文标题（巴利没有对应标题，内容属于前一节）
SEQ_SKIP_HEAD = {("08_visuddhimagga_00", "ရည်ရွယ်ချက်အကျိုး")}

# 改登记后任务重排、旧任务键消失时：新任务 → 它取代的旧任务键（--redo 通过时删掉旧结果）
SEQ_SUPERSEDE = {("08_visuddhimagga_00", 385): [389]}

SEQ_MAX_SENT = 30      # 打包上限（单个组超出时整组成一个任务）
SEQ_MAX_CHARS = 9000


def lead_nums(t):
    """块首段号 → [号…]（区间展开）；没有返回 []。ဝ 当 ၀ 读。"""
    m = LEAD_RE.match(t)
    if not m:
        return []
    a = int(m.group(1).replace("ဝ", "၀").translate(str.maketrans(MYD, "0123456789")))
    if not m.group(2):
        return [a]
    b = int(m.group(2).replace("ဝ", "၀").translate(str.maketrans(MYD, "0123456789")))
    return list(range(a, b + 1)) if a <= b <= a + 50 else [a]


def pali_units(paras_json, sents):
    """巴利单元：[{tok, cs, paras}]，tok 为 cs 号或 "H"。"""
    units = []
    prev = object()
    body = True            # 上一个标题之后有没有正文段（有才另开 H 单元，与缅文侧一致）
    for x in sorted(paras_json, key=lambda x: x["paragraph"]):
        cs, lv = x.get("cs_para"), x["level"]
        if lv < 8:
            if body or not units or units[-1]["tok"] != "H":
                units.append({"tok": "H", "cs": None, "paras": []})
            body = False
            prev = object()
            continue
        if lv >= 100 and sents.get(x["paragraph"]):
            body = True
        if cs is None and lv >= 100 and sents.get(x["paragraph"]) and units:
            # 没有 cs 号的正文段（巴利 68 书首）：单独成一个不参与配对的单元
            units.append({"tok": ("p", x["paragraph"]), "cs": None, "paras": [x["paragraph"]]})
            prev = object()
            continue
        if cs is None or lv < 100:
            continue
        if cs != prev:
            units.append({"tok": cs, "cs": cs, "paras": []})
            prev = cs
        if sents.get(x["paragraph"]):
            units[-1]["paras"].append(x["paragraph"])
    return units


def mm_units(blocks, book):
    """缅文单元：[{toks, blocks}]；toks 为 ["H"] 或 [号…]（区间多个号），无号为 [None]。"""
    units, cur, started = [], object(), False
    shifts = sorted((k[1], d) for k, d in NUM_SHIFT.items() if k[0] == book)
    flat_blocks = []
    for k, t, c in blocks:             # 标题里吞了正文（HTML 标题没闭合好）：首行作标题，其余作正文块
        if k in ("h1", "h2", "h3", "h4") and "\n" in t.strip():
            head, _, rest = t.strip().partition("\n")
            flat_blocks += [(k, head, c), ("text", rest, ("h", id(t)))]
        else:
            flat_blocks.append((k, t, c))
    start = SEQ_START.get(book)
    for k, t, c in flat_blocks:
        if start:                       # 正文从登记的标题起（之前是译者序言）
            if (k, t.strip()) == start:
                start = None
            continue
        if k in ("h1", "h2", "h3", "h4") and (book, t.strip()) in SEQ_SKIP_HEAD:
            continue
        if k in ("h1", "h2", "h3", "h4"):
            started = True
            hn = lead_nums(t)            # 「### ၁။ ကုသလတိက်」式带号标题（论母等无段标处）当编号单元
            if hn:
                units.append({"toks": hn, "text": []})
            elif not units or units[-1]["toks"] != ["H"] or units[-1]["text"]:
                units.append({"toks": ["H"], "text": []})
            continue
        if k == "page" or k == "note":
            continue
        if c is not None and c != cur:
            cur, started = c, True
            nums = lead_nums(t)
            if nums and shifts:
                d = 0
                for s0, dd in shifts:
                    if nums[0] >= s0:
                        d = dd
                nums = [n + d for n in nums]
            units.append({"toks": nums or [None], "text": []})
        if not started or not t.strip():
            continue
        units[-1]["text"].append(t)
    return units


def seq_groups(pu, mu):
    """两边单元序列配对 → 组 [(pali 单元下标列表, 缅文单元下标列表)]。"""
    import difflib
    ptok = [u["tok"] for u in pu]
    mtok, mref = [], []
    for j, u in enumerate(mu):
        for t in u["toks"]:
            mtok.append(t if t is not None else ("x", j))
            mref.append(j)
    sm = difflib.SequenceMatcher(None, ptok, mtok, autojunk=False)
    pm = {}                                    # pali 单元 → 配上的缅文单元
    for i, j, n in sm.get_matching_blocks():
        for k in range(n):
            pm[i + k] = mref[j + k]
    groups, last_m = [([], [])], -1
    for i in range(len(pu)):
        if i in pm and pm[i] != last_m:
            m = pm[i]
            # 上一个配对之后、本配对之前没配上的缅文单元并入前一组
            groups[-1][1].extend(range(last_m + 1, m))
            groups.append(([i], [m]))
            last_m = m
        else:
            groups[-1][0].append(i)
    groups[-1][1].extend(range(last_m + 1, len(mu)))
    return [g for g in groups if g[0] or g[1]]


def seq_tasks(blocks, paras_json, sents, book, meta, notes, cuts=None, dump=None):
    pu = pali_units(paras_json, sents)
    mu = mm_units(blocks, book)
    groups = seq_groups(pu, mu)
    for bk, lo, hi in SEQ_MERGE:
        if bk != book:
            continue
        inside = [k for k, (pis, _) in enumerate(groups)
                  if any(lo <= p <= hi for i in pis for p in pu[i]["paras"])]
        if len(inside) > 1:
            a0, a1 = inside[0], inside[-1]
            merged = ([i for g in groups[a0:a1 + 1] for i in g[0]],
                      [j for g in groups[a0:a1 + 1] for j in g[1]])
            groups[a0:a1 + 1] = [merged]
    # 统一成 (巴利句表, 缅文块表, 缅文编号, cs 表)；长组按切点切开（同 --story）
    groups = [([{"para": p, "ws": s["ws"], "we": s["we"], "text": s["text"]}
                for i in pis for p in pu[i]["paras"] for s in sents.get(p, [])],
               [t for j in mis for t in mu[j]["text"]],
               [n for j in mis for n in mu[j]["toks"] if isinstance(n, int)],
               [pu[i]["cs"] for i in pis]) for pis, mis in groups]
    if cuts or dump:
        # title 位放组序号，切开后据此找回原组；缅文编号只记在切开后的首块
        g4 = apply_cuts([(pl, mm, True, k) for k, (pl, mm, _, _) in enumerate(groups)], cuts or {})
        cs_of = {p: u["cs"] for u in pu for p in u["paras"]}
        groups = [(pl, mm, groups[k][2] if first else [],
                   groups[k][3] if first else sorted({cs_of.get(x["para"]) for x in pl} - {None}))
                  for pl, mm, first, k in g4]
        if dump:
            dump_long([(pl, mm, True, "") for pl, mm, _, _ in groups], dump)
    tasks, cur = [], None

    def flush():
        if cur and cur["pali"]:
            text = "\n".join(cur["mm"]).strip()
            used = {k[1:-1]: notes[k[1:-1]] for k in NOTE_RE.findall(text)}
            tasks.append({"cs_para": cur["pali"][0]["para"], "paras": sorted({p["para"] for p in cur["pali"]}),
                          "n_sent": len(cur["pali"]), "pali_book": meta.get("pali_book", ""),
                          "src_book": book, "seq": True,
                          "cs": sorted({c for c in cur["cs"] if c is not None}),
                          "mm_nums": cur["nums"], "pali": cur["pali"], "mm": text}
                         | ({"notes": used} if used else {}))
        elif cur and "".join(cur["mm"]).strip():
            print(f"  缅文无对应巴利，未出题：{''.join(cur['mm'])[:60]}…", file=sys.stderr)

    for pali, mm, nums, css in groups:
        if cur is not None and cur["pali"] and (
                len(cur["pali"]) + len(pali) > SEQ_MAX_SENT
                or sum(map(len, cur["mm"])) + sum(map(len, mm)) > SEQ_MAX_CHARS):
            flush()
            cur = None
        if cur is None:
            cur = {"pali": [], "mm": [], "nums": [], "cs": []}
        cur["pali"] += pali
        cur["mm"] += mm
        cur["nums"] += nums
        cur["cs"] += css
    flush()
    tasks = merge_outliers(tasks)
    for t in tasks:
        old = SEQ_SUPERSEDE.get((book, t["cs_para"]))
        if old:
            t["merged"] = old
    return tasks


# ── 按故事配对（--story，法句注、本生注）──────────────────────────────────────
# 缅译正文没有段号：以故事为单位配对。巴利故事 = level 4 的「N. …」标题（本生注一集
# 可能是 level 5 的「[N] k. …」）到下一个故事或品/集标题（level ≤ 3）为止；缅文故事 =
# 「N။ …」/「N - …」的 h2 标题到下一个 h1/h2。两边编号都按品（集）从 1 重起：先把各自的
# 「品长」序列（每品几个故事）对齐，定出这一册在巴利书里的范围，品内按顺序一一配。
# --verses（本生注）：故事内再按偈号切——缅文块首「N။」与巴利 cs_para 是同一套偈号，
# 只是起点不同，所以两边各减去本故事第一个偈号后再做顺序配对。
STORY_HEAD_RE = re.compile(r"^(?:\[(\d+)\]\s*)?(\d+)\.\s*\S")
MM_STORY_RE = re.compile(r"^\s*([၀-၉][၀-၉ဝ]*)\s*[။\-–]")


def pali_stories(books):
    """[(paras_json, sents)…] → [{k, title, units:[{tok, paras, book}]}]。"""
    out = []
    last = None                     # 上一故事最后的偈号：故事开头的散文段还沿用它
    for bi, (pj, sents) in enumerate(books):
        cur = None
        for x in sorted(pj, key=lambda x: x["paragraph"]):
            toc, lv = x["toc"].strip(), x["level"]
            m = STORY_HEAD_RE.match(toc) if (lv == 4 or (lv in (5, 6) and "[" in toc)) else None
            if lv < 8 and m:
                cur = {"k": int(m.group(2)), "title": toc, "units": [], "carry": last, "verse": False}
                out.append(cur)
                continue
            if lv <= 3:
                cur = None
                continue
            if cur is not None and lv == 8 and re.fullmatch(r"\d+\s*\.", toc):
                cur["verse"] = True         # 偈号段「N.」：从这里起才按偈号分单元
            if cur is None or lv < 8 or not sents.get(x["paragraph"]):
                continue
            cs = x.get("cs_para")
            last = cs
            # 首个偈号段之前的散文（含沿用上一故事末偈号的段、或标题处已换成本故事偈号的段）不算偈
            if cs == cur["carry"] or not cur["verse"]:
                cs = None
            else:
                cur["carry"] = object()     # 出现新偈号后不再沿用
            u = cur["units"]
            if not u or u[-1]["tok"] != cs or u[-1]["book"] != bi:
                u.append({"tok": cs, "paras": [], "book": bi})
            u[-1]["paras"].append(x["paragraph"])
    return out


MM_PROSE_RE = re.compile(r"[း့]|သည်|၏")   # 缅甸语散文的标志；用缅文字母写的巴利原文里没有


def verse_like(t):
    """块首「N။」后第一小节是巴利（偈行或逐词释义的词条），不是缅甸语散文（梦的编号、列举清单）。"""
    m = re.match(r"^\s*[၀-၉ဝ]+\s*[။\-–]\s*([^၊။]*)", t)
    return bool(m) and not MM_PROSE_RE.search(m.group(1))


# 缅文故事标题没有「N။」编号的书（大集的十大本生）：按登记的本生名依次开故事，编号从 k0 起；
# 其余 h1/h2（ပဏာမ、重复的本生名、…ဝတ္ထု）不另开故事。
MM_STORY_NAMES = {
    "08_jataka_06": (1, ["တေမိယ", "မဟာဇနက", "သုဝဏ္ဏသာမ", "နေမိ", "မဟောသဓ"]),
    "08_jataka_07": (6, ["ဘူရိဒတ်", "စန္ဒကုမာရ", "နာရဒ", "ဝိဓုရ", "ဝေဿန္တရာ"]),
}


def mm_stories(blocks, verses=False, book=None):
    """md 块 → [{k, title, units:[{toks, text}]}]；故事内按块首「N။」开单元。"""
    out, cur = [], None
    names = MM_STORY_NAMES.get(book)
    for k, t, c in blocks:
        if names and k in ("h1", "h2"):
            i = len(out)
            if i < len(names[1]) and t.replace("\u200c", "").strip().startswith(names[1][i]):
                cur = {"k": names[0] + i, "title": t.strip(), "units": [{"toks": [None], "text": []}]}
                out.append(cur)
            continue
        if k in ("h1", "h2"):
            m = MM_STORY_RE.match(t) if k == "h2" else None
            cur = None
            if m:
                cur = {"k": my2int(m.group(1)), "title": t.strip(), "units": [{"toks": [None], "text": []}]}
                out.append(cur)
            continue
        if cur is None or k != "text" or not t.strip():
            continue
        n = lead_nums(t)
        if n and (not verses or verse_like(t)):
            cur["units"].append({"toks": n, "text": []})
        cur["units"][-1]["text"].append(t)
    return out


def my2int(s):
    return int(s.replace("ဝ", "၀").translate(str.maketrans(MYD, "0123456789")))


def story_runs(ks):
    """编号序列 → 每品的 (起始下标, 长度)：编号回到 1 处开新品。"""
    runs = []
    for i, k in enumerate(ks):
        if k == 1 or not runs:
            runs.append([i, 0])
        runs[-1][1] += 1
    return runs


def pair_stories(ps, ms):
    """品长序列找最佳连续对齐 → [(巴利故事, 缅文故事)]。"""
    pr, mr = story_runs([s["k"] for s in ps]), story_runs([s["k"] for s in ms])
    best = max(range(len(pr) - len(mr) + 1),
               key=lambda o: sum(pr[o + i][1] == mr[i][1] for i in range(len(mr))))
    pairs, bad = [], []
    for i, (m0, ml) in enumerate(mr):
        p0, pl = pr[best + i]
        if pl != ml:
            bad.append((i + 1, pl, ml))
        pk = {ps[p0 + j]["k"]: ps[p0 + j] for j in range(pl)}
        for j in range(ml):
            m = ms[m0 + j]
            if m["k"] in pk:
                pairs.append((pk[m["k"]], m))
    if bad:
        print(f"  品长不符（品序, 巴利, 缅文）：{bad}", file=sys.stderr)
    return pairs


# 故事内要合并的相邻组：(书, 首组首巴利段号, 共几组)。缅文与巴利把同一段内容放在不同偈后时用
STORY_JOIN = {("08_jataka_03", 3276, 4),    # Baka：缅文每偈后讲典故，巴利集中在第 74 偈后
              ("08_jataka_05", 1650, 2),    # Mahābodhi：第 159–176 偈的注释巴利在第 177 偈后，缅文在各偈后
              ("08_jataka_05", 953, 2),     # 114:953/969 缅文叙事落在后一偈之后（agent 报告边界错开）
              ("08_jataka_05", 1754, 2),    # 114:1754/1763 同上
              ("08_jataka_04", 4294, 4),    # 十首 Dhammaṃ cara 偈巴利在 4294 组，缅文偈与释义在 4320–4326 三组
              ("08_jataka_04", 4589, 2)}    # 4589 偈的词注巴利在 4619，缅文释义在 4589
LONG_SENT, LONG_CHARS = 80, 20000      # 超过即算长组，需要切点


def apply_cuts(groups, cuts):
    """按切点把长组切开。cuts: {"组首巴利段号": [[巴利段号, 缅文块序号, 缅文块开头], …]}。
    切点由 agent 读 --dump-long 的目录后给出（data/tasks/<book>-cuts.json）。"""
    out = []
    for pali, mm, first, title in groups:
        cs = cuts.get(str(pali[0]["para"])) if pali else None
        if not cs:
            out.append((pali, mm, first, title))
            continue
        pi, mi, drift = 0, 0, 0
        for para, mj0, head in sorted(cs, key=lambda c: c[1]):
            pj = next((k for k, s_ in enumerate(pali) if s_["para"] == para), None)
            h = head.strip()[:10]
            mj = mj0 + drift                  # 前面的切点已发现的序号偏移
            if not (0 <= mj < len(mm) and mm[mj].strip().startswith(h)):
                # 块序号变了（md 重出后块的拆合有变）：按块开头在组内找，取离（校正后）原序号最近的
                hits = [j for j in range(mi + 1, len(mm)) if mm[j].strip().startswith(head.strip())]
                mj = min(hits, key=lambda j: abs(j - mj)) if hits else -1
                if mj >= 0:
                    drift = mj - mj0
            if pj is None or mj < 0 or pj <= pi or mj <= mi:
                sys.exit(f"切点无效：组 {pali[0]['para']} 的 {para}/{mj}「{head[:20]}」")
            out.append((pali[pi:pj], mm[mi:mj], first and pi == 0, title))
            pi, mi = pj, mj
        out.append((pali[pi:], mm[mi:], first and pi == 0, title))
    return out


def dump_long(groups, path):
    """长组的分段目录（巴利段号+开头 / 缅文块序号+开头），给 agent 定切点。"""
    with open(path, "w", encoding="utf-8") as f:
        for pali, mm, first, title in groups:
            if not pali or len(pali) <= LONG_SENT and sum(map(len, mm)) <= LONG_CHARS:
                continue
            f.write(f"\n######## 组 {pali[0]['para']}  {title}  巴利 {len(pali)} 句，缅文 {sum(map(len, mm))} 字\n")
            f.write("-- 巴利段（段号 句数：开头）\n")
            for para in sorted({s_["para"] for s_ in pali}, key=lambda x: [s_["para"] for s_ in pali].index(x)):
                ss = [s_["text"] for s_ in pali if s_["para"] == para]
                f.write(f"P{para} ({len(ss)})：{ss[0][:110]}\n")
            f.write("-- 缅文块（序号 字数：开头）\n")
            for j, t in enumerate(mm):
                f.write(f"M{j} ({len(t)})：{t.strip()[:110]}\n")
    print(f"  长组目录 → {path}", file=sys.stderr)


def join_skewed(groups, hi=2.5, lo=0.35):
    """同一故事内相邻两组缅/巴字数比一高一低（相对全书中位数）：缅文把巴利放在后一偈之后的
    内容提前讲了（或反之），任务边界会错开——两组并成一组。反复做到没有这样的相邻对为止。"""
    ratio = lambda g: sum(map(len, g[1])) / max(1, sum(len(s_["text"]) for s_ in g[0]))
    rs = sorted(ratio(g) for g in groups if g[0])
    med = rs[len(rs) // 2] if rs else 1
    n = 0
    while True:
        for i in range(len(groups) - 1):
            a_, b_ = groups[i], groups[i + 1]
            if not (a_[0] and b_[0]) or b_[2]:          # 下一组是新故事的首组：不跨故事
                continue
            ra, rb = ratio(a_) / med, ratio(b_) / med
            if (ra > hi and rb < lo) or (ra < lo and rb > hi):
                groups[i:i + 2] = [(a_[0] + b_[0], a_[1] + b_[1], a_[2], a_[3], *[x + y for x, y in zip(a_[4:], b_[4:])])]
                n += 1
                break
        else:
            break
    if n:
        print(f"  字数比一高一低的相邻组合并 {n} 处", file=sys.stderr)
    return groups


def story_tasks(blocks, books, book, meta, notes, verses, cuts=None, dump=None):
    ps = pali_stories(books)
    ms = mm_stories(blocks, verses, book)
    pairs = pair_stories(ps, ms)
    print(f"  巴利故事 {len(ps)}，缅文故事 {len(ms)}，配上 {len(pairs)}", file=sys.stderr)
    multi = len(books) > 1
    groups = []                     # [(pali 句列表, 缅文块列表, 故事首组?)]
    for p, m in pairs:
        pu = [{"tok": u["tok"], "paras": u["paras"], "book": u["book"]} for u in p["units"]]
        mu = m["units"]
        if verses:
            # 两边偈号起点不同：取让最多偈号对上的差值（不能只用首号相减——缅文故事里
            # 首个「N။」有时是列举编号，或首偈漏了编号，整个故事就错开一偈）
            pn = [u["tok"] for u in pu if isinstance(u["tok"], int)]
            mn = [t for u in mu for t in u["toks"] if isinstance(t, int)]
            ps_ = set(pn)
            cand = {p_ - m_ for p_ in pn for m_ in mn}
            # 平局取 |差值| 小的（缅文故事里的列举清单「၁။…၁၆။」会和偈号造成平局）
            d = max(sorted(cand), key=lambda d: (sum(m_ + d in ps_ for m_ in mn), -abs(d))) if cand else 0
            pu2 = [dict(u, tok=u["tok"] if isinstance(u["tok"], int) else ("p", i))
                   for i, u in enumerate(pu)]
            mu2 = [dict(u, toks=[(t + d) if isinstance(t, int) else None for t in u["toks"]])
                   for u in mu]
            # 缅文先连列几首偈的原文、再从头编号给逐词释义：同一偈号出现两次。后一次不当分界，
            # 并把两次出现之间的组合成一组（偈原文与释义才会和巴利的偈、注落在同一任务）
            seen, dup = {}, []
            for j, u in enumerate(mu2):
                for q, t in enumerate(u["toks"]):
                    if t is None:
                        continue
                    if t in seen:
                        dup.append((seen[t], j))
                        u["toks"][q] = None
                    else:
                        seen[t] = j
            gs = seq_groups(pu2, mu2)
            for j0, j1 in dup:
                ga = next((k for k, g in enumerate(gs) if j0 in g[1]), None)
                gb = next((k for k, g in enumerate(gs) if j1 in g[1]), None)
                if ga is not None and gb is not None and gb > ga:
                    gs[ga:gb + 1] = [([i for g in gs[ga:gb + 1] for i in g[0]],
                                      [j for g in gs[ga:gb + 1] for j in g[1]])]
        else:
            gs = [(list(range(len(pu))), list(range(len(mu))))]
        for gi, (pis, mis) in enumerate(gs):
            pali = []
            for i in pis:
                bi = pu[i]["book"]
                for para in pu[i]["paras"]:
                    for s_ in books[bi][1].get(para, []):
                        pali.append({"para": para, "ws": s_["ws"], "we": s_["we"], "text": s_["text"]}
                                    | ({"book": str(books_ids(meta)[bi])} if multi else {}))
            groups.append((pali, [t for j in mis for t in mu[j]["text"]], gi == 0, p["title"]))
    groups = apply_cuts(groups, cuts or {})
    for bk, p0, n in STORY_JOIN:
        if bk != book:
            continue
        i = next((i for i, g in enumerate(groups) if g[0] and g[0][0]["para"] == p0), None)
        if i is None:
            sys.exit(f"STORY_JOIN 找不到组 {p0}")
        js = groups[i:i + n]
        groups[i:i + n] = [([s_ for g in js for s_ in g[0]], [t for g in js for t in g[1]], js[0][2], js[0][3])]
    if verses:
        groups = join_skewed(groups)
    if dump:
        dump_long(groups, dump)
    tasks, cur = [], None

    def flush():
        if cur and cur["pali"]:
            text = "\n".join(cur["mm"]).strip()
            used = {k[1:-1]: notes[k[1:-1]] for k in NOTE_RE.findall(text)}
            b0 = cur["pali"][0].get("book")
            key = cur["pali"][0]["para"] + (1000000 * books_ids(meta).index(int(b0)) if b0 else 0)
            tasks.append({"cs_para": key, "paras": sorted({p["para"] for p in cur["pali"]}),
                          "n_sent": len(cur["pali"]), "pali_book": meta.get("pali_book", ""),
                          "src_book": book, "seq": True, "stories": cur["titles"],
                          "pali": cur["pali"], "mm": text}
                         | ({"notes": used} if used else {}))

    packs = []                      # 小组打包：(巴利, 缅文, 以故事首组开头?, 标题, 故事标题列表)
    for pali, mm, first, title in groups:
        if packs and packs[-1][0] and (
                len(packs[-1][0]) + len(pali) <= SEQ_MAX_SENT
                and sum(map(len, packs[-1][1])) + sum(map(len, mm)) <= SEQ_MAX_CHARS):
            pp = packs[-1]
            packs[-1] = (pp[0] + pali, pp[1] + mm, pp[2], pp[3], pp[4] + ([title] if first else []))
        else:
            packs.append((list(pali), list(mm), first, title, [title] if first else []))
    if verses:                      # 打包后任务之间也会一高一低（每偈只有一两句的长故事）
        packs = join_skewed(packs)
    for pali, mm, first, title, titles in packs:
        cur = {"pali": pali, "mm": mm, "titles": titles}
        flush()
    return tasks


def books_ids(meta):
    return [int(x) for x in str(meta.get("pali_book", "")).split(",") if x.strip()]


def merge_outliers(tasks, lo=0.4, hi=2.5):
    """缅文/巴利字数比偏离全书中位数的相邻任务（一个太少、一个太多）多半是边界错开：
    把含「少」也含「多」的连续偏离任务合成一个任务。"""
    import statistics
    if len(tasks) < 5:
        return tasks
    ratio = [len(t["mm"]) / max(1, sum(len(p["text"]) for p in t["pali"])) for t in tasks]
    med = statistics.median(ratio)
    kind = ["l" if r < med * lo else "h" if r > med * hi else "" for r in ratio]
    out, i = [], 0
    while i < len(tasks):
        j = i
        while j < len(tasks) and kind[j]:
            j += 1
        run = tasks[i:j] if j > i else []
        if run and {"l", "h"} <= set(kind[i:j]) and len(run) > 1:
            t = dict(run[0])
            for u in run[1:]:
                t["paras"] = sorted(set(t["paras"]) | set(u["paras"]))
                t["pali"] = t["pali"] + u["pali"]
                t["mm"] = (t["mm"] + "\n" + u["mm"]).strip()
                t["cs"] = sorted(set(t["cs"]) | set(u["cs"]))
                t["mm_nums"] = t["mm_nums"] + u["mm_nums"]
                if u.get("notes"):
                    t["notes"] = t.get("notes", {}) | u["notes"]
            t["n_sent"] = len(t["pali"])
            out.append(t)
            i = j
        else:
            out.extend(run or [tasks[i]])
            i = max(j, i + 1)
    return out


# 译者在正文里加括号说明的书：整行的括号块、句中 ≥PAREN_MIN 字的括号 → 脚注（对齐后 {{note|…}}）
PAREN_NOTE_BOOKS = {"08_jataka_06", "08_jataka_07"}
PAREN_MIN = 40


def paren_notes(blocks, notes, keep=()):
    """长括号说明 → 占位符 ⟦nK⟧，内容进 notes。整行的括号块挂到前一个正文块末尾。
    keep：括号内容开头（去空白后前 30 字）在清单里的不转——那是巴利原文的译文，留在正文对齐。"""
    nid = 100000                       # 与 anchor_notes 的编号错开
    kept = {re.sub(r"\s+", "", k)[:30] for k in keep}
    is_kept = lambda inner: re.sub(r"\s+", "", inner)[:30] in kept
    whole = re.compile(r"^\s*\((.+)\)\s*။?\s*$", re.S)
    prev = None
    texts = [b for b in blocks if b[0] == "text"]
    for i, b in enumerate(texts):
        if not b[1].strip():
            continue
        if prev is not None and b[1].lstrip().startswith("(") and not _balanced(b[1]):
            # 跨几个段落的括号说明：收到括号配平处为止（闭括号那段可能被换页并上了后续正文，
            # 配平之后的文字留作正文）
            d, done = 0, False
            for j in range(i, min(i + 12, len(texts))):
                t = texts[j][1]
                for q, ch in enumerate(t):
                    d += {"(": 1, ")": -1}.get(ch, 0)
                    if d == 0:
                        head = "\n".join(x[1] for x in texts[i:j]) + ("\n" if j > i else "") + t[:q]
                        if is_kept(head.strip()[1:]):
                            done = None
                            break
                        nid += 1
                        notes[f"n{nid}"] = re.sub(r"\s*\n\s*", " ", head.strip()[1:].strip())
                        prev[1] = prev[1].rstrip() + f"⟦n{nid}⟧"
                        for x in texts[i:j]:
                            x[1] = ""
                        texts[j][1] = re.sub(r"^\s*။?\s*", "", t[q + 1:])
                        done = True
                        break
                if done or done is None:
                    break
            if done:
                continue            # 配平那段剩下的正文留给后面的循环照常处理
        m = whole.match(b[1])
        if m and prev is not None and _balanced(m.group(1)) and not is_kept(m.group(1)):
            nid += 1
            notes[f"n{nid}"] = m.group(1).strip()
            prev[1] = prev[1].rstrip() + f"⟦n{nid}⟧"
            b[1] = ""
            continue
        out, p, t = [], 0, b[1]
        while p < len(t):
            if t[p] == "(":
                e, d = p, 0
                while e < len(t):
                    d += {"(": 1, ")": -1}.get(t[e], 0)
                    if d == 0:
                        break
                    e += 1
                if d == 0 and e - p - 1 >= PAREN_MIN and not is_kept(t[p + 1:e]):
                    nid += 1
                    notes[f"n{nid}"] = t[p + 1:e].strip()
                    out.append(f"⟦n{nid}⟧")
                    p = e + 1
                    continue
            out.append(t[p])
            p += 1
        b[1] = "".join(out)
        prev = b
    return notes


def _balanced(s):
    d = 0
    for ch in s:
        d += {"(": 1, ")": -1}.get(ch, 0)
        if d < 0:
            return False
    return d == 0


def join_pages(blocks):
    """注记体书：去掉巴利本页码「[၅၇]†」、段号上的 †、没配上注记的注号 ⁽N⁾；
    被分页（及页末注记）截断的一句接回上一块（顿号后补空格，否则直接相连）。"""
    out, brk = [], False
    for b in blocks:
        k, t, c = b
        if k in ("page", "note"):
            brk = True
            out.append(b)
            continue
        if k != "text":
            brk = False
            out.append(b)
            continue
        t = SUP_LEFT_RE.sub("", PAGE_MARK_RE.sub("", t).replace("†", ""))
        if brk and t.strip() and not lead_nums(t):   # 换页后以「N။」起头的是新段/新偈，不接
            j = len(out) - 1
            while j >= 0 and out[j][0] in ("page", "note"):
                j -= 1
            if (j >= 0 and out[j][0] == "text" and out[j][2] == c and out[j][1].strip()
                    and not re.search(r"[။”\"':]\s*$", out[j][1])):
                sep = " " if re.search(r"[၊,]\s*$", out[j][1]) else ""
                out[j] = ["text", out[j][1].rstrip() + sep + t.lstrip(), c]
                brk = False
                continue
        brk = False
        out.append([k, t, c])
    return out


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
    blocks = [list(b) for b in parse_md(io.open(a.md, encoding="utf-8").read())]
    notes, unplaced = anchor_notes(blocks)
    if a.story or any(b[0] == "note" and b[1].strip() == NOTE_HEAD for b in blocks):
        blocks = join_pages(blocks)
    if os.path.basename(a.md)[:-3] in PAREN_NOTE_BOOKS:
        kf = os.path.join(os.path.dirname(a.cuts or a.out), os.path.basename(a.md)[:-3] + "-parenkeep.json")
        paren_notes(blocks, notes, json.load(open(kf)) if os.path.exists(kf) else ())
    if a.story:
        books = []
        for pp, cc in zip(a.paras.split(","), a.cst.split(",")):
            sents = {}
            for l in open(cc):
                r = json.loads(l)
                if not re.fullmatch(r"[\d\-–. ]*", r["text"].strip()):
                    sents.setdefault(r["para"], []).append(r)
            for v in sents.values():
                v.sort(key=lambda r: r["ws"])
            books.append((json.load(open(pp)), sents))
        cuts = json.load(open(a.cuts)) if a.cuts and os.path.exists(a.cuts) else {}
        tasks = story_tasks(blocks, books, os.path.basename(a.md)[:-3], md_meta(a.md),
                            notes, a.verses, cuts, a.dump_long)
        return write_tasks(a, tasks, unplaced)
    if a.seq:
        sents = {}
        for l in open(a.cst):
            r = json.loads(l)
            sents.setdefault(r["para"], []).append(r)
        for v in sents.values():
            v.sort(key=lambda r: r["ws"])
        cuts = json.load(open(a.cuts)) if a.cuts and os.path.exists(a.cuts) else {}
        tasks = seq_tasks(blocks, json.load(open(a.paras)), sents,
                          os.path.basename(a.md)[:-3], md_meta(a.md), notes, cuts, a.dump_long)
        return write_tasks(a, tasks, unplaced)
    mm = {}
    for k, t, c in blocks:
        if c is None or k in SKIP_KINDS or k == "note":
            continue
        mm.setdefault(c, []).append(t)
    for (bk, c), n in MOVE_TO_PREV.items():
        if bk == os.path.basename(a.md)[:-3] and c in mm:
            mm[c - 1] += mm[c][:n]
            mm[c] = mm[c][n:]
    for (bk, c), (n, to) in SPLIT_PARA.items():
        if bk == os.path.basename(a.md)[:-3] and c in mm:
            mm.setdefault(to, [])[:0] = mm[c][n:]
            mm[c] = mm[c][:n]

    cs_map, l8 = {}, set()
    pb = str(md_meta(a.md).get("pali_book", ""))
    for x in json.load(open(a.paras)):
        cs = CS_FIX.get((pb, x["paragraph"]), x.get("cs_para"))
        if cs is not None and x["level"] >= 100:
            cs_map.setdefault(cs, []).append(x["paragraph"])
        elif cs is not None and x["level"] < 8 and not x["toc"].strip():
            # 巴利 64 的 418、650 段：正文段被标成空标题的 3 级段
            cs_map.setdefault(cs, []).append(x["paragraph"])
        elif cs is not None and x["level"] == 8:
            # 段号标题段：多数只有「N.」，巴利 64（清净道论）有的整段正文都在这一段里
            l8.add(x["paragraph"])
            cs_map.setdefault(cs, []).append(x["paragraph"])

    sents = {}
    for l in open(a.cst):
        r = json.loads(l)
        if r["para"] in l8 and re.fullmatch(r"[\d\-–. ]*", r["text"].strip()):
            continue                  # 只有段号的句子不出题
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
        used = {k[1:-1]: notes[k[1:-1]] for k in NOTE_RE.findall(text)}
        tasks.append({"cs_para": cs, "paras": paras, "n_sent": len(pali),
                      "pali_book": meta.get("pali_book", ""),
                      "src_book": os.path.basename(a.md)[:-3],
                      "pali": pali, "mm": text}
                     | ({"notes": used} if used else {}))
    if a.attach:
        tasks = attach_orphans(tasks, cs_map, sents)
    tasks = merge_next(tasks, os.path.basename(a.md)[:-3])
    return write_tasks(a, tasks, unplaced)


def attach_orphans(tasks, cs_map, sents):
    """缅译没写段号的巴利段（译文并在前一段里）：把它的巴利句接到前一个任务末尾。
    只处理落在本册缅文段号范围之内的空档。"""
    if not tasks:
        return tasks
    have = {t["cs_para"] for t in tasks}
    lo, hi = min(have), max(have)
    by = {t["cs_para"]: t for t in tasks}
    for cs in sorted(cs_map):
        if not lo < cs < hi or cs in have:
            continue
        prev = max(c for c in have if c < cs)
        paras = sorted(cs_map[cs])
        pali = [{"para": p, "ws": s["ws"], "we": s["we"], "text": s["text"]}
                for p in paras for s in sents.get(p, [])]
        if not pali:
            continue
        t = by[prev]
        t["paras"] = sorted(set(t["paras"]) | set(paras))
        t["pali"] += pali
        t["n_sent"] += len(pali)
        t.setdefault("attached", []).append(cs)
        print(f"  巴利 cs {cs} 缅译无段号，并入 {prev}", file=sys.stderr)
    return tasks


def merge_next(tasks, book):
    """按 MERGE_NEXT 把相邻段并成一个任务。"""
    by = {t["cs_para"]: t for t in tasks}
    drop = set()
    for (bk, c), k in MERGE_NEXT.items():
        if bk != book or c not in by:
            continue
        t = by[c]
        for d in range(1, k + 1):
            u = by.get(c + d)
            if u is None:
                continue
            t["paras"] = sorted(set(t["paras"]) | set(u["paras"]))
            t["pali"] += u["pali"]
            t["n_sent"] += u["n_sent"]
            t["mm"] = t["mm"] + "\n" + u["mm"]
            if u.get("notes"):
                t["notes"] = t.get("notes", {}) | u["notes"]
            t.setdefault("merged", []).append(c + d)
            drop.add(c + d)
    return [t for t in tasks if t["cs_para"] not in drop]


def supersede(tasks, old_path):
    """重出任务时，旧任务文件里消失的键记进覆盖它（首句落在其范围内）的新任务的 merged，
    新任务通过时 align_daemon 会删掉这些旧键的结果。"""
    old = [json.loads(l) for l in open(old_path)]
    new_keys = {t["cs_para"] for t in tasks}
    pos = lambda s_: (int(s_.get("book") or 0), s_["para"], s_["ws"])
    span = [(pos(t["pali"][0]), pos(t["pali"][-1]), t) for t in tasks if t["pali"]]
    n = 0
    for o in old:
        if o["cs_para"] in new_keys or not o["pali"]:
            continue
        p0 = pos(o["pali"][0])
        hit = next((t for lo, hi, t in span if lo <= p0 <= hi), None)
        if hit is None:
            sys.exit(f"旧任务 {o['cs_para']} 找不到取代它的新任务")
        hit.setdefault("merged", []).append(o["cs_para"])
        n += 1
    print(f"  取代旧任务 {n} 个", file=sys.stderr)


def write_tasks(a, tasks, unplaced):
    if getattr(a, "supersede", None):
        supersede(tasks, a.supersede)
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    with open(a.out, "w") as f:
        for t in tasks:
            f.write(json.dumps(t, ensure_ascii=False) + "\n")
    nn = sum(len(t.get("notes", {})) for t in tasks)
    print(f"{len(tasks)} 个任务，共 {sum(t['n_sent'] for t in tasks)} 句 → {a.out}"
          f"（脚注 {nn} 条转为 {{{{note}}}}，{len(unplaced)} 条找不到引用标记）")
    if unplaced:   # 找不到标记的脚注另存清单，不进正文
        up = os.path.splitext(a.out)[0] + "-notes-unplaced.jsonl"
        with open(up, "w") as f:
            for c, t in unplaced:
                f.write(json.dumps({"cs_para": c, "text": t}, ensure_ascii=False) + "\n")
        print(f"  未锚定脚注清单 → {up}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--md", required=True)
    ap.add_argument("--paras", required=True)
    ap.add_argument("--cst", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--lo", type=int, default=0)
    ap.add_argument("--hi", type=int, default=10**9)
    ap.add_argument("--attach", action="store_true",
                    help="缅译没写段号的巴利段并入前一段的任务（清净道论等注记体书）")
    ap.add_argument("--story", action="store_true",
                    help="按故事配对（法句注、本生注）；--paras/--cst 可逗号分隔多本巴利书")
    ap.add_argument("--supersede", help="旧任务文件：消失的旧键记进取代它的新任务的 merged")
    ap.add_argument("--cuts", help="配合 --story/--seq：长组切点文件（JSON）")
    ap.add_argument("--dump-long", help="配合 --story/--seq：把仍超长的组的分段目录写到此文件")
    ap.add_argument("--verses", action="store_true",
                    help="配合 --story：故事内按偈号再切（本生注）")
    ap.add_argument("--seq", action="store_true",
                    help="顺序配对：缅译段号与 cs_para 不能逐号对应的书（见 docs/ALIGN.md）")
    main(ap.parse_args())
