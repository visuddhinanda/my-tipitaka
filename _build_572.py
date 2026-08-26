# -*- coding: utf-8 -*-
"""Build + verify alignment for cs_para 572-582 (11 Pali sentences).
Merges the trailing colophon line (no Pali counterpart) into the last entry.
"""
import json, re, sys

SRC = "_orig_572.txt"
OUT = "_align_572.json"

orig = open(SRC, encoding="utf-8").read().rstrip("\n")
lines = orig.split("\n")
assert len(lines) == 12, len(lines)
assert all(l.strip() for l in lines)

# entries: 11 entries, n=1 each; last entry appends the colophon line
entries = []
for k in range(11):
    ln = lines[k]
    if k < 10:                       # lines 0..9 -> entries 1..10, keep trailing '\n'
        entries.append({"n": 1, "text": ln + "\n"})
    else:                            # line 10 (sentence 11) + line 11 (colophon)
        entries.append({"n": 1, "text": ln + "\n" + lines[11]})

align = {"align": entries}

# ---- verification ----
total_n = sum(e["n"] for e in entries)
assert total_n == 11, total_n
assert all(e["text"].strip() for e in entries)

joined = "".join(e["text"] for e in entries)
assert joined == orig, "exact concatenation mismatch"
flat = lambda s: re.sub(r"\s+", "", s)
assert flat(joined) == flat(orig), "whitespace-normalized mismatch"

with open(OUT, "w", encoding="utf-8") as f:
    json.dump(align, f, ensure_ascii=False)
print("OK  entries=%d  sum(n)=%d  exact_match=%s  flat_match=%s"
      % (len(entries), total_n, joined == orig, flat(joined) == flat(orig)))
print("OUT", OUT)
