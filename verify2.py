# -*- coding: utf-8 -*-
import json

with open('orig2.txt', encoding='utf-8') as f:
    raw = f.read()
lines = raw.split('\n')
if lines and lines[-1] == '':
    lines = lines[:-1]
assert len(lines) == 5, f"expected 5 lines, got {len(lines)}"

b1 = 'ပါရာဇိကအာပတ်သင့်၏၊'   # line 1 form (no space)
b2 = 'ပါရာဇိကအာပတ် သင့်၏၊'  # lines 2,3 form (with space)

def cut(line, sep):
    assert line.count(sep) == 1, (sep, line.count(sep))
    idx = line.index(sep)
    return line[:idx + len(sep)], line[idx + len(sep):]

a1, a2 = cut(lines[0], b1)
a3, a4 = cut(lines[1], b2)
a5, a6 = cut(lines[2], b2)
a7 = lines[3]
a8 = lines[4]

segs = [a1, a2, a3, a4, a5, a6, a7, a8]
for i, s in enumerate(segs, 1):
    assert s.strip() != '', f"segment {i} is empty!"

joined = ''.join(segs)
original_no_nl = ''.join(lines)
assert joined == original_no_nl, "CONCATENATION MISMATCH"
assert joined == raw.replace('\n', '')

ns = [1, 1, 1, 1, 1, 1, 4, 1]
assert sum(ns) == 11

out = {"align": [{"n": n, "text": t} for n, t in zip(ns, segs)]}
print(json.dumps(out, ensure_ascii=False))
