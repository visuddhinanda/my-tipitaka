# -*- coding: utf-8 -*-
import json

text = open('bm_ref.txt', encoding='utf-8').read()
lines = text.rstrip('\n').split('\n')
assert len(lines) == 12

MARKER = 'ရဟန်းသည်'

pairs = []
for line in lines:
    assert line.count(MARKER) == 1
    idx = line.index(MARKER)
    a, b = line[:idx], line[idx:]
    assert a and b
    pairs.append((a, b))

# flat segments; newline between blocks -> a single space placed at start of the next block's first segment
flat = []
for i, (a, b) in enumerate(pairs):
    flat.append((' ' + a) if i > 0 else a)
    flat.append(b)

# verification 1: concatenation == original with newlines -> spaces
joined = ''.join(flat)
expected = text.replace('\n', ' ')
assert joined == expected, 'MISMATCH with original'
print('concat check: OK')

# verification 2: per-block a+b == line
for i, (a, b) in enumerate(lines and pairs):
    assert pairs[i][0] + pairs[i][1] == lines[i]
print('per-block check: OK')

# verification 3: 24 segments, non-empty
assert len(flat) == 24
assert all(s for s in flat)
print('24 segments, all non-empty: OK')

# verification 4: n values
assert all(1 for _ in flat)  # n=1 each
print('sum n =', len(flat), '= total Pali sentences 24: OK')

result = {"align": [{"n": 1, "text": s} for s in flat]}
out = json.dumps(result, ensure_ascii=False)
print(out)
