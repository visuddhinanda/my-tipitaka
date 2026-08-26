#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Split Burmese translation of V 420 (cs_para 1762-1765) into alignment segments.

Rule: segments concatenated (newlines treated as spaces) must equal the original;
sum(n) must equal the number of Pali sentences (19).
"""
import json, sys

with open("_orig_420.txt", encoding="utf-8") as f:
    original = f.read().rstrip("\n")  # the given text ends at '။' with no trailing newline

norm = original.replace("\r\n", "\n").replace("\n", " ")

# ---- split boundaries: each anchor's next occurrence (searching forward) ----
# Seg 12 spans the para-C/para-D line break (Pali 12 "...suṇātu me" ends at para D start).
anchors = [
    "နာတော်မူလော့၊",          # end seg 1  (P 1)  para A
    "ဆိုတတ်ကုန်၏၊",            # end seg 2  (P 2)  para A
    "မစွန့်ကုန်၊",              # end seg 3  (P 3)  para A
    "ဆိုဆုံးမ ရာ၏၊",           # end seg 4  (P 4)  para A
    "ဤကား သိစေခြင်းတည်း။",    # end seg 5  (P 5)  para A
    "နာတော်မူလော့၊",          # end seg 6  (P 6)  para B
    "ဆိုတတ်ကုန်၏၊",            # end seg 7  (P 7)  para B
    "မစွန့်ကုန်၊",              # end seg 8  (P 8)  para B
    "ဆိုဆုံးမ၏၊",               # end seg 9  (P 9)  para B
    "ဆိတ်ဆိတ် နေရာ၏၊",       # end seg 10 (P 10) para B
    "ပြောဆိုရာ၏။",            # end seg 11 (P 11) para B
    "နာတော်မူလော့၊",          # end seg 12 (P 12) para C + para D start
    "ဆိုတတ်ကုန်၏၊",            # end seg 13 (P 13) para D
    "မစွန့်ကုန်၊",              # end seg 14 (P 14) para D
    "ဆိုဆုံးမ၏၊",               # end seg 15 (P 15) para D
    "ဆိတ်ဆိတ် နေရာ၏၊",       # end seg 16 (P 16) para D
    "ပြောဆိုရာ၏။",            # end seg 17 (P 17) para D
    "ဆိုဆုံးမအပ်ပြီ၊",          # end seg 18 (P 18) para E
]

# n per segment: 1 for all 19 entries (each covers exactly one Pali sentence)
ns = [1] * 19

ends = []
pos = 0
for a in anchors:
    idx = norm.find(a, pos)
    if idx == -1:
        print("ANCHOR NOT FOUND:", repr(a), "after pos", pos)
        sys.exit(1)
    ends.append(idx + len(a))
    pos = ends[-1]

bounds = [0] + ends + [len(norm)]
texts = [norm[bounds[i]:bounds[i + 1]] for i in range(len(bounds) - 1)]

# ---- verifications ----
ok = True
if len(texts) != len(ns):
    print("SEGMENT COUNT MISMATCH:", len(texts), "vs", len(ns))
    ok = False
if sum(ns) != 19:
    print("SUM(n) =", sum(ns), "!= 19")
    ok = False
for i, t in enumerate(texts):
    if not t.strip():
        print("EMPTY SEGMENT", i + 1)
        ok = False
joined = "".join(texts)
if joined != norm:
    ok = False
    for i, (a, b) in enumerate(zip(joined, norm)):
        if a != b:
            print("DIFF at index", i, "seg:", repr(joined[max(0, i - 15):i + 15]),
                  "orig:", repr(norm[max(0, i - 15):i + 15]))
            break
print("segments:", len(texts), "| sum(n):", sum(ns), "| concatenation == original:", joined == norm)

if ok:
    align = {"align": [{"n": n, "text": t} for n, t in zip(ns, texts)]}
    with open("_align_420.json", "w", encoding="utf-8") as f:
        json.dump(align, f, ensure_ascii=False, indent=1)
    print("WROTE _align_420.json")
    for i, (n, t) in enumerate(zip(ns, texts), 1):
        print(f"--- seg {i:02d} (n={n}) starts: {t[:30]!r} ... ends: {t[-20:]!r}")
else:
    sys.exit(2)
