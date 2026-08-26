# -*- coding: utf-8 -*-
"""Build corrected alignment for cs_para 78 by splitting the authoritative
task mm text at semantic sentence boundaries, then validate with the repo's
exact checker logic (tools/check_align.py: flat whitespace compare)."""
import json, re, sys

flat = lambda s: re.sub(r"\s+", "", s)

# ---- load authoritative Burmese source (what the checker compares against)
mm = None
for line in open("data/tasks/01_vinaya_01.jsonl", encoding="utf-8"):
    d = json.loads(line)
    if d["cs_para"] == 78:
        mm = d["mm"]
        task = d
        break
assert mm is not None
N = mm.replace("\n", " ")          # newlines treated as spaces

# ---- semantic boundaries: each marker ends one fragment (kept in that fragment)
markers = [
    "မှီဝဲ၍ ",                    # end E1  (Pali 1)
    "လျှောက်ထား၏၊ ",            # end E2  (Pali 2)
    "ဥပါလိက ",                  # end E3  (Pali 3)
    "(၅၂) ",                     # end E4  (Pali 4)
    "ကြည်ညိုတတ်၏၊ ",            # end E5  (Pali 5)
    "ထိုဥပါသိကာမသည် ",         # end E6  (Pali 6)
    "အယူရှိလေ၏၊ ",             # end E7  (Pali 7)
    "(လျှောက်ထား၏)။ ",         # end E8  (Pali 8)
    "(ပြောဆို၏)။ ",             # end E9  (Pali 9)
    "လျှောက်၏၊ ",               # end E10 (Pali 10)
    "ဆိုတိုင်းပြု၏၊ ",           # end E11 (Pali 11)
    "မသင့်၊ ",                   # end E12 (Pali 12)
]

# ---- slice fragments; assert markers unique & in order
pos = 0
frags = []
for m in markers:
    i = N.find(m, pos)
    assert i != -1 and N.count(m) == 1, f"marker not unique/absent: {m!r}"
    frags.append(N[pos:i + len(m)])
    pos = i + len(m)
frags.append(N[pos:])              # E13 (Pali 13) to end
assert len(frags) == 13

# ---- structure checks
assert all(f.strip() for f in frags), "empty fragment!"
assert sum(1 for _ in frags) == 13
ns = [1] * 13                       # every entry covers exactly one Pali sentence

# ---- checker comparison (exact logic of tools/check_align.py)
joined = "".join(frags)
print("flat(len) orig:", len(flat(mm)), " joined:", len(flat(joined)))
print("flat equality:", flat(joined) == flat(mm))
print("sum(n):", sum(ns), " n_sent:", task["n_sent"])
if flat(joined) != flat(mm):
    import difflib
    sm = difflib.SequenceMatcher(None, flat(mm), flat(joined), autojunk=False)
    for tag, i1, i2, j1, j2 in [o for o in sm.get_opcodes() if o[0] != "equal"]:
        print(tag, flat(mm)[i1:i2][:40], "|", flat(joined)[j1:j2][:40])
    sys.exit(1)

# ---- paragraph-crossing check per group
k = 0
for g, n in zip(frags, ns):
    seg = task["pali"][k:k + n]
    k += n
    assert len({s["para"] for s in seg}) == 1, seg

# ---- dump final JSON
out = {"align": [{"n": n, "text": t} for n, t in zip(ns, frags)]}
with open("_align_78_fixed.json", "w", encoding="utf-8") as fh:
    json.dump(out, fh, ensure_ascii=False)
print("written _align_78_fixed.json")
for i, g in enumerate(out["align"], 1):
    print(f"  E{i}: n={g['n']} len={len(g['text'])} :: {g['text'][:42]}...")
