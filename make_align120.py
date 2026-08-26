# -*- coding: utf-8 -*-
import json

with open('align120_orig.txt', encoding='utf-8') as f:
    orig = f.read()

norm = orig.replace('\n', ' ')

e1_end = "ပါရာဇိကအာပတ် သင့်၏။"          # end of Pali sentence 1
e2_end = "မုခမဂ်ကို စပ်ယှက်စေကုန်၏။"       # end of Pali sentence 2 (2nd occurrence)
e3_end = "အာပတ် မသင့်။"                  # end of Pali sentence 3
e5_start = " ရန်သူမင်း"                   # start of Pali sentence 5 enumeration (with preceding space)

assert norm.count(e1_end) == 1, ('e1', norm.count(e1_end))
assert norm.count(e2_end) == 2, ('e2', norm.count(e2_end))
assert norm.count(e3_end) == 1, ('e3', norm.count(e3_end))
assert norm.count(e5_start) == 1, ('e5', norm.count(e5_start))

c1 = norm.index(e1_end) + len(e1_end)
first = norm.index(e2_end, c1)
c2 = norm.index(e2_end, first + 1) + len(e2_end)
c3 = norm.index(e3_end, c2) + len(e3_end)
c4 = norm.index(e5_start, c3)

entries = [norm[:c1], norm[c1:c2], norm[c2:c3], norm[c3:c4], norm[c4:]]

assert ''.join(entries) == norm, 'tiling mismatch'
assert all(e.strip() for e in entries), 'empty entry'

ns = [1, 1, 1, 1, 2]   # [120],[120],[120],[121],[122]+[122]
assert sum(ns) == 6

result = {"align": [{"n": n, "text": t} for n, t in zip(ns, entries)]}
out = json.dumps(result, ensure_ascii=False, indent=1)
with open('align120.json', 'w', encoding='utf-8') as f:
    f.write(out)

print('OK  sum_n =', sum(ns))
for i, e in enumerate(entries):
    print(i, 'len=', len(e), 'start=', repr(e[:15]), 'end=', repr(e[-15:]))
print('---JSON---')
print(out)
