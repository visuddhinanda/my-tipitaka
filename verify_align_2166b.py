# -*- coding: utf-8 -*-
import json

# --- Load authoritative Burmese text from the task file ---
rec = None
with open("data/tasks/01_vinaya_01.jsonl", encoding="utf-8") as f:
    for line in f:
        obj = json.loads(line)
        if obj.get("cs_para") == 552:
            rec = obj
            break
mm = rec["mm"]
assert mm.count("\n") == 5, "expected 6 lines"

# --- Cross-check against markdown copy (my_tipi table) ---
md_lines = []
with open("md/01_vinaya_01.md", encoding="utf-8") as f:
    lines = f.readlines()
for i in range(len(lines)):
    if lines[i].startswith("၅၅၂။ ဘုန်းတော်ကြီး"):
        md_lines = [l.rstrip("\n") for l in lines[i:i+6]]
        break
assert len(md_lines) == 6
md_text = "\n".join(md_lines)
print("md copy == task mm:", md_text == mm)

# --- Build segments by slicing the normalized mm (newlines -> spaces) at unique anchors ---
norm = mm.replace("\n", " ")

# seg1: setting / time clause of S1 (ends with the time clause)
e1 = norm.index("သီတင်းသုံးနေတော်မူသောအခါ") + len("သီတင်းသုံးနေတော်မူသောအခါ")
# seg2: S2 subject chunk = text between end of seg1 and the S3 quote marker
e2 = norm.index("''မြတ်စွာဘုရားသည်", e1)
# seg3: S3 = quote + main clause, ends at "ပြုလုပ်စေကုန်၏။"
e3 = norm.index("ပြုလုပ်စေကုန်၏။", e2) + len("ပြုလုပ်စေကုန်၏။")
# seg4: S4+S5, ends at the criticism verbs
e4 = norm.index("ပြောဆိုကြကုန်၏၊", e3) + len("ပြောဆိုကြကုန်၏၊")
# seg5: S6 (both halves incl. pe), ends at the question
e5 = norm.index("စိစစ်မေးမြန်းတော်မူ၏။", e4) + len("စိစစ်မေးမြန်းတော်မူ၏။")
# seg6: S7
e6 = norm.index("(လျှောက်ကြကုန်၏)။", e5) + len("(လျှောက်ကြကုန်၏)။")
# seg7: S8, ends at "ကြည်ညိုစေခြင်းငှါလည်းကောင်း။ပ။"
e7 = norm.index("ကြည်ညိုစေခြင်းငှါလည်းကောင်း။ပ။", e6) + len("ကြည်ညိုစေခြင်းငှါလည်းကောင်း။ပ။")
# seg8: S9 = rest
e8 = len(norm)

bounds = [0, e1, e2, e3, e4, e5, e6, e7, e8]
segs = [norm[bounds[i]:bounds[i+1]] for i in range(8)]
ns = [1, 1, 1, 2, 1, 1, 1, 1]

# --- Verification ---
assert sum(ns) == 9
for s in segs:
    assert s in norm and s.strip(), "bad segment"
assert "".join(segs) == norm, "concatenation mismatch"
print("VERIFY OK: 8 segments, n sum =", sum(ns), ", concatenation == mm (newlines->spaces)")

for i, (n, s) in enumerate(zip(ns, segs), 1):
    print("--- seg %d (n=%d, %d chars) ---" % (i, n, len(s)))
    print(s)
    print()

# --- Emit JSON ---
align = [{"n": n, "text": t} for n, t in zip(ns, segs)]
out = json.dumps({"align": align}, ensure_ascii=False)
print("JSON:")
print(out)
