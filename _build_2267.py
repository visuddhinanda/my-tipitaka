#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Split Burmese translation of V 589 (cs_para 2267-2270) into alignment segments.

Rule: segments concatenated (newlines treated as spaces) must equal the original;
sum(n) must equal the number of Pali sentences (38).
"""
import json, sys

with open("_orig_2267.txt", encoding="utf-8") as f:
    original = f.read()

norm = original.replace("\r\n", "\n").replace("\n", " ")

# ---- split boundaries: each anchor's next occurrence (searching forward) ----
anchors = [
    "အလိုရှိအပ်၏။",          # end seg 1  (P 1)
    "ကောင်းတည်း။",            # end seg 2  (P 2)
    "တန်ဆာတည်း။",             # end seg 3  (P 3)
    "ဆိုအပ်၏။",               # end seg 4  (P 4)
    "နှစ်မျိုးလုံးတည်း။",        # end seg 5  (P 5)
    "ဝတ္ထုတည်း။",              # end seg 6  (P 6)
    "သင့်၏။",                 # end seg 7  (P 7)
    "သင့်၏။",                 # end seg 8  (P 8)
    "သင့်၏။",                 # end seg 9  (P 9)
    "သင့်၏။",                 # end seg 10 (P 10)
    "သင့်၏။",                 # end seg 11 (P 11)
    "သင့်၏။",                 # end seg 12 (P 12)
    "သင့်၏။",                 # end seg 13 (P 13)
    "သင့်၏။",                 # end seg 14 (P 14)
    "သင့်၏။",                 # end seg 15 (P 15)
    "စွန့်ရမည်။",              # end seg 16 (P 16) first occurrence
    "စွန့်ရမည်။",              # end seg 17 (P 17) second occurrence
    "လက်အုပ်ချီပြီးလျှင် -",    # end seg 18 (P 18)
    "ရောက်ပါသည်၊",            # end seg 19 (P 19)
    "ရှိပါသည်၊",               # end seg 20 (P 20)
    "ဆိုရာ၏။",                # end seg 21 (P 21)
    "ဒေသနာကြားရမည်၊",         # end seg 22 (P 22)
    "ခံယူရမည်၊",              # end seg 23 (P 23)
    "လာအံ့၊",                 # end seg 24 (P 24)
    "ပြောရမည်၊",              # end seg 25 (P 25) first occurrence
    "ဆိုအံ့၊",                 # end seg 26 (P 26-27)
    "မဆိုရ၊",                 # end seg 27 (P 28)
    "ပြောရမည်။",              # end seg 28 (P 29)
    "သုံးဆောင်အပ်၏။",         # end seg 29 (P 30)
    "ကောင်း၏၊",               # end seg 30 (P 31) first occurrence
    "ပြောရမည်၊",              # end seg 31 (P 32-33) second occurrence
    "ကောင်း၏၊",               # end seg 32 (P 34) second occurrence
    "သိရာ၏။",                # end seg 33 (P 35)
    "သမုတ်ရမည်၊",             # end seg 34 (P 36) second occurrence
    "တောင်းပန်ရမည်၊",          # end seg 35 (P 37)
]

# n per segment: 1 for all except seg 26 (P 26-27) and seg 31 (P 32-33)
ns = [1] * 25 + [2, 1, 1, 1, 1, 2, 1, 1, 1, 1, 1]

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
if sum(ns) != 38:
    print("SUM(n) =", sum(ns), "!= 38")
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
    with open("_align_2267.json", "w", encoding="utf-8") as f:
        json.dump(align, f, ensure_ascii=False, indent=1)
    print("WROTE _align_2267.json")
    # human-readable listing
    for i, (n, t) in enumerate(zip(ns, texts), 1):
        print(f"--- seg {i:02d} (n={n}) starts: {t[:30]!r} ... ends: {t[-20:]!r}")
else:
    sys.exit(2)
