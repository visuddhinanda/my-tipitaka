# -*- coding: utf-8 -*-
"""Segment the Burmese translation of wikipali cs_para=21 (para [30], 19 Pali
sentences) into contiguous slices, one per Pali sentence (or merged group).

The original Burmese text is taken verbatim from data/tasks/01_vinaya_01.jsonl
(cs_para=21 -> mm), which is exactly the 【缅译原文】 of the task prompt.
Boundary whitespace (space / newline) is kept at the END of the preceding
segment so that "".join(SEGS) == orig exactly.
"""
import json

# ---- load the exact original text ----
orig = None
with open("data/tasks/01_vinaya_01.jsonl", encoding="utf-8") as f:
    for line in f:
        d = json.loads(line)
        if d["cs_para"] == 21:
            orig = d["mm"]
            assert d["n_sent"] == 19 and d["paras"] == [30]
            break
assert orig is not None and orig.count("\n") == 8

# ---- segment start anchors (in order; each must occur exactly where the
#      next segment begins; identical anchors for seg 3 & 4 are resolved by
#      searching after the previous occurrence) ----
STARTS = [
    "၂၁။ ",                                                        # 1: Pali 1
    "''ဤသာသနာတော်",                                               # 2: Pali 2-4 (merged: reordered)
    "သာရိပုတြာ သင် ဆိုင်းငံ့ဦးလော့၊",                                # 3: Pali 5
    "သာရိပုတြာ သင် ဆိုင်းငံ့ဦးလော့၊",                                # 4: Pali 6
    "မြတ်စွာဘုရားသည်သာလျှင်",                                      # 5: Pali 7
    "သာရိပုတြာ ဤ (သာသနာတော်) ၌ အာသဝေါတရားလျှင် တည်ရာရှိကုန်သော",     # 6: Pali 8
    "သာရိပုတြာ ဤ (သာသနာတော်) ၌ အာသဝေါတရားလျှင် တည်ရှိရာကုန်သော",     # 7: Pali 9
    "သာရိပုတြာ သံဃာသည် ညဉ့်အများကို သိသော",                       # 8: Pali 10
    "သာရိပုတြာ သံဃာသည်ညဉ့်အများကို သိသော",                        # 9: Pali 11
    "သာရိပုတြာ သံဃာသည် ပြန့်ပြောများပြားသည်၏ အဖြစ်သို့ မရောက်သေးသမျှ",  # 10: Pali 12
    "သာရိပုတြာ သံဃာသည် ပြန့်ပြောများပြားသည်၏ အဖြစ်သို့ရောက်သော",      # 11: Pali 13
    "သာရိပုတြာ သံဃာသည် လာဘ်များသည်၏ အဖြစ်သို့ မရောက်သေးသမျှ",       # 12: Pali 14
    "သာရိပုတြာ သံဃာသည် လာဘ်များသည်၏ အဖြစ်သို့ ရောက်သော",          # 13: Pali 15
    "သာရိပုတြာ သံဃာသည် အကြားအမြင် (ဗဟုသုတ) များပြားသည်၏ အဖြစ်သို့ မရောက်သေးသမျှ",  # 14: Pali 16
    "သာရိပုတြာ သံဃာသည် အကြားအမြင် (ဗဟုသုတ) များပြားသည်၏ အဖြစ်သို့ ရောက်သော",  # 15: Pali 17
    "သာရိပုတြာ (ယခုအခါ) ရဟန်းသံဃာသည်",                            # 16: Pali 18
    "သာရိပုတြာ ဤရဟန်း ငါးရာတို့တွင်",                               # 17: Pali 19
]
assert len(STARTS) == 17

# ---- compute cut positions ----
pos = [0]
for a in STARTS[1:]:
    # find the next occurrence strictly after the previous segment's start
    p = orig.find(a, pos[-1] + 1)
    assert p != -1, "anchor not found: %r" % a[:30]
    pos.append(p)
pos.append(len(orig))

SEGS = [orig[pos[i]:pos[i + 1]] for i in range(len(STARTS))]

# ---- n values: Pali sentences covered by each segment ----
NS = [1, 3, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1]

# ---- verification ----
joined = "".join(SEGS)
assert joined == orig, "concatenation mismatch!"
assert sum(NS) == 19, "n sum mismatch: %d" % sum(NS)
assert all(s.strip() for s in SEGS), "empty segment!"
# every segment must start at its anchor
for s, a in zip(SEGS, STARTS):
    assert s.startswith(a)

for i, (n, s) in enumerate(zip(NS, SEGS), 1):
    print("seg %2d n=%d | %s..." % (i, n, s[:50].replace("\n", "\\n")))

# ---- output ----
align = [{"n": n, "text": t} for n, t in zip(NS, SEGS)]
print(json.dumps({"align": align}, ensure_ascii=False, separators=(",", ":")))
