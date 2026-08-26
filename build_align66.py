# -*- coding: utf-8 -*-
"""Build the cs_para 66 alignment: cut the Burmese translation (mm) into
28 contiguous segments, one per Pali sentence. Editorial footnotes with no
Pali counterpart are absorbed into the adjacent mātikā entries (next entry)."""
import json, re, sys

tasks = [json.loads(l) for l in open("data/tasks/01_vinaya_01.jsonl", encoding="utf-8")]
t = next(x for x in tasks if x["cs_para"] == 66)
mm = t["mm"].strip()
assert t["n_sent"] == 28, t["n_sent"]
assert len(t["pali"]) == 28

flat = lambda s: re.sub(r"\s+", "", s)

# line breaks between blocks may be treated as spaces (task rule 5)
norm = mm.replace("\n", " ")

# end-of-sentence markers, found sequentially in order.
# S2 and S3 share the same string (no space before သင့်) -> sequential find.
# S5..S16 repeat three closing phrases -> sequential find.
ends = [
    "ပါရာဇိကအာပတ် သင့်၏၊",                                   # S1
    "ပါရာဇိကအာပတ်သင့်၏၊",                                   # S2 (1st)
    "ပါရာဇိကအာပတ်သင့်၏၊",                                   # S3 (2nd)
    "ထုလ္လစ္စဉ်းအာပတ် သင့်၏။",                              # S4
    "ပြုကျင့်၏၊",                                            # S5
    "ဖျက်ဆီးအပ်ကုန်၏၊",                                     # S6
    "ဖျက်ဆီးအပ်၏၊",                                         # S7
    "ပြုကျင့်၏၊",                                            # S8
    "ဖျက်ဆီးအပ်ကုန်၏၊",                                     # S9
    "ဖျက်ဆီးအပ်၏၊",                                         # S10
    "ပြုကျင့်၏၊",                                            # S11
    "ဖျက်ဆီးအပ်ကုန်၏၊",                                     # S12
    "ဖျက်ဆီးအပ်၏၊",                                         # S13
    "ပြုကျင့်၏၊",                                            # S14
    "ဖျက်ဆီးအပ်ကုန်၏၊",                                     # S15
    "ဖျက်ဆီးအပ်၏၊",                                         # S16
    "အာပတ်မသင့်။",                                           # S17
    "အခန်းပြီး၏။",                                           # S18
    "တိတ္ထိအသွင်ဖြင့် ကျူးလွန်သော ရဟန်းများဝတ္ထု၊",           # S19
    "လိင်ပြန်သူ နှစ်ပါးဝတ္ထု။",                              # S20
    "လိင်ရှည်သော ရဟန်းဝတ္ထု၊",                              # S21
    "သစ်သားရုပ် ဝတ္ထု။",                                     # S22
    "အရိုးစုဝတ္ထု၊",                                          # S23
    "တို့ထိသော ရဟန်းဝတ္ထု။",                                # S24
    "ရဟန်းလေးပါးဝတ္ထု၊",                                     # S25
    " ဘာရု ကစ္ဆကရဟန်းဝတ္ထု။",                                # S26 (anchor after the 'ေသော' part)
    "သာမဏေမဝတ္ထု၊",                                          # S27
    # S28 = rest of the text
]

cuts = []
pos = 0
for m in ends:
    i = norm.find(m, pos)
    if i == -1:
        print("MARKER NOT FOUND:", repr(m), file=sys.stderr)
        sys.exit(1)
    pos = i + len(m)
    cuts.append(pos)

segments = []
prev = 0
for c in cuts:
    segments.append(norm[prev:c])
    prev = c
segments.append(norm[prev:])

# ---- mechanical verification ----
joined = "".join(segments)
if joined != norm:
    for i, (a, b) in enumerate(zip(joined, norm)):
        if a != b:
            print("MISMATCH at char", i, repr(joined[i-20:i+20]),
                  "VS", repr(norm[i-20:i+20]), file=sys.stderr)
            break
    sys.exit(1)
assert flat(joined) == flat(mm), "flat mismatch"
assert len(segments) == 28
assert all(s.strip() for s in segments), "empty segment"

ns = [1] * 28
assert sum(ns) == t["n_sent"] == 28

# every n-group must lie inside one wikipali paragraph
k = 0
for g_n, seg in zip(ns, segments):
    pali = t["pali"][k:k + g_n]
    k += g_n
    assert len({p["para"] for p in pali}) == 1, pali
assert k == 28

print("OK: %d segments, sum(n) = %d, flat==orig: True" % (len(segments), sum(ns)))
for i, (s, n) in enumerate(zip(segments, ns)):
    print("--- seg %d (n=%d, len=%d)" % (i + 1, n, len(s)))
    print(s)

result = {"align": [{"n": n, "text": s} for n, s in zip(ns, segments)]}
with open("align66.json", "w", encoding="utf-8") as f:
    json.dump(result, f, ensure_ascii=False)
print("\nJSON written to align66.json")
