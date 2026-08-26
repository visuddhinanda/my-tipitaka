#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Verify segmentation of cs_para 427 (paras 1786-1789, 20 Pali sentences)
against the authoritative mm text, using the same logic as tools/check_align.py."""
import json, re

tasks = [json.loads(l) for l in open("data/tasks/01_vinaya_01.jsonl", encoding="utf-8")]
t = next(x for x in tasks if x["cs_para"] == 427)
mm = t["mm"]
flat = lambda s: re.sub(r"\s+", "", s)

# Sequential anchors: split after each anchor; next segment starts right after.
anchors = [
    "နာတော်မူလော့၊",                 # end s1
    "သင့်သည်ကိုပြု၏၊",               # end s2 (para1 form)
    "မစွန့်၊",                         # end s3
    "ကောင်းစွာဆိုဆုံးမရာ၏၊",          # end s4
    "သိစေခြင်းတည်း။",                 # end s5 (para1 end)
    "နာတော်မူလော့၊",                 # end s6
    "မပြောဆိုသင့် သည်ကို ပြု၏၊",     # end s7
    "မစွန့်၊",                         # end s8
    "ဆိုဆုံးမ၏၊",                      # end s9
    "ဆိတ်ဆိတ် နေရာ၏၊",              # end s10
    "ပြောဆိုရာ၏။",                    # end s11 (para2 end)
    "အကြောင်းကိုပြောဆိုပါ၏။",        # end s12 (para3 end)
    "နာတော်မူလော့၊",                 # end s13
    "သင့်သည်ကို ပြု၏၊",              # end s14 (para4 form)
    "မစွန့်၊",                         # end s15
    "ဆိုဆုံးမ၏၊",                      # end s16
    "ဆိတ်ဆိတ် နေရာ၏၊",              # end s17
    "ပြောဆိုရာ၏။",                    # end s18 (para4 end)
    "ဆိုဆုံးမ အပ်ပြီ၊",                # end s19
]
# 20 segments => 19 split points, remainder is s20.

pos = 0
segs = []
for a in anchors:
    i = mm.find(a, pos)
    assert i != -1, f"anchor not found: {a!r} at pos {pos}"
    end = i + len(a)
    segs.append(mm[pos:end])
    pos = end
segs.append(mm[pos:])

assert len(segs) == 20, len(segs)
ns = [1] * 20
assert sum(ns) == t["n_sent"] == 20
assert all(s.strip() for s in segs)
assert flat("".join(segs)) == flat(mm), "JOIN MISMATCH — concatenation != original"

# cross-para check: assign n=1 each, group pali by segment index
k = 0
for idx, (s, n) in enumerate(zip(segs, ns)):
    seg = t["pali"][k:k + n]
    k += n
    assert len({p["para"] for p in seg}) == 1, f"cross-para at seg {idx+1}"
    # print para per segment for eyeballing
    print(f"{idx+1:2d} n={n} para={seg[0]['para']} ws={seg[0]['ws']}  {s!r}")

print("\nALL CHECKS PASSED")
# dump final JSON
out = {"align": [{"n": n, "text": s} for s, n in zip(segs, ns)]}
with open("_align_427.json", "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=1)
print(json.dumps(out, ensure_ascii=False))
