# -*- coding: utf-8 -*-
"""Build alignment for cs_para 357 ([1526]-[1531], 30 Pali sentences) from the
authoritative source md/01_vinaya_01.md. Verifies that the concatenation of all
segments reproduces the original Burmese text exactly."""
import json
import re

SRC = "md/01_vinaya_01.md"

# ---- 1. extract section 357 paragraphs (strip <!--page--> markup) ----
lines = open(SRC, encoding="utf-8").read().splitlines()
start = lines.index("@@ 357") + 1
end = lines.index("@@ 358")
paras = []
for ln in lines[start:end]:
    s = ln.strip()
    if not s or s == "<!--page-->":
        continue
    paras.append(s)

assert len(paras) == 24, f"expected 24 paragraphs, got {len(paras)}"

full = "\n".join(paras)

# ---- 2. cut each 4-paragraph group: [A: P1-2, B: P3-4, C: P5] ----
M1 = "ဖဲသွား၏၊"   # end of "monk instructed & departed" clause
M2 = "မညွှန်း၊"    # end of "did not instruct [specs]" clause

align = []
nsum = 0
for g in range(6):
    p1, p2, p3, p4 = paras[g * 4:(g + 1) * 4]
    i1 = p1.index(M1) + len(M1)
    i2 = p1.index(M2, i1) + len(M2)
    a = p1[:i1]
    b = p1[i1:i2]
    c = p1[i2:] + "\n" + p2 + "\n" + p3 + "\n" + p4
    if g < 5:  # keep the paragraph separator before the next group
        c += "\n"
    for seg, n in ((a, 2), (b, 2), (c, 1)):
        assert seg.strip() != "", "empty segment!"
        align.append({"n": n, "text": seg})
    nsum += 2 + 2 + 1

# ---- 3. verify ----
assert nsum == 30, f"n sum = {nsum}, expected 30"
joined = "".join(x["text"] for x in align)
assert joined == full, "CONCATENATION MISMATCH!"

# report n values per Pali-sentence group for the record
assert [a["n"] for a in align] == [2, 2, 1] * 6

print("OK: 18 segments, sum(n)=30, concatenation == original")
out = json.dumps({"align": align}, ensure_ascii=False)
open("align_357.json", "w", encoding="utf-8").write(out)
print(out)
