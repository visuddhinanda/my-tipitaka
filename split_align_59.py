#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import json, sys

path = "/mnt/visuddhinanda/workspace/my-tipitaka/orig_align_59.txt"
with open(path, encoding="utf-8") as f:
    raw = f.read()

assert not raw.endswith("\n"), "file must not end with newline"
lines = raw.split("\n")
print("num lines:", len(lines), file=sys.stderr)
for i, ln in enumerate(lines):
    print(f"line {i}: len={len(ln)} head={ln[:30]!r} tail={ln[-30:]!r}", file=sys.stderr)

# cut markers per line (in order of appearance)
MARKERS = {
    0: ["ပါရာဇိကအာပတ် သင့်၏။", "စပ်ယှက်စေကုန်၏၊"],
    1: ["စပ်ယှက်စေကုန်၏၊"],
    2: ["ပါရာဇိကအာပတ် သင့်၏။", "စပ်ယှက်စေကုန်၏၊"],
    3: ["စပ်ယှက်စေကုန်၏၊"],
    4: ["ပါရာဇိက အာပတ်သင့်၏။", "စပ်ယှက်စေကုန်၏၊"],
}

segments = []  # list of (paragraph_index, text)
for li, markers in MARKERS.items():
    L = lines[li]
    cuts = []
    pos = 0
    for m in markers:
        idx = L.find(m, pos)
        assert idx != -1, f"marker {m!r} not found in line {li} (after pos {pos})"
        after = idx + len(m)
        # boundary whitespace (space) belongs to the FOLLOWING segment
        cuts.append(after)
        pos = after + 1
    starts = [0] + cuts
    ends = cuts + [len(L)]
    for s, e in zip(starts, ends):
        seg = L[s:e]
        assert seg != "", f"empty segment in line {li} at {s}:{e}"
        segments.append((li, seg))

# attach paragraph newline as trailing char of the last segment of each paragraph
# (paragraph boundary between line i and i+1)
out_texts = []
for k, (li, seg) in enumerate(segments):
    t = seg
    if li < len(lines) - 1:
        # this segment is the last of its paragraph if the next segment is from a later line
        if k + 1 < len(segments) and segments[k + 1][0] > li:
            t = t + "\n"
    out_texts.append(t)

joined = "".join(out_texts)
print("join == raw:", joined == raw, file=sys.stderr)
if joined != raw:
    import difflib
    sm = difflib.SequenceMatcher(None, raw, joined)
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag != "equal":
            print(tag, repr(raw[i1:i2]), "->", repr(joined[j1:j2]), file=sys.stderr)

# n values: one per segment, all 1 (13 Pali sentences total)
n_vals = [1] * len(out_texts)
print("num segments:", len(out_texts), "sum n:", sum(n_vals), file=sys.stderr)
assert sum(n_vals) == 13
assert len(out_texts) == 13
assert all(t != "" for t in out_texts)

align = [{"n": n, "text": t} for n, t in zip(n_vals, out_texts)]
print(json.dumps({"align": align}, ensure_ascii=False))
