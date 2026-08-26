# -*- coding: utf-8 -*-
import json, sys

with open('_orig_1058.txt', encoding='utf-8') as f:
    text = f.read()

lines = text.split('\n')
assert len(lines) == 15, "expected 15 lines, got %d" % len(lines)
assert lines[0].startswith('၂၇၃။'), lines[0][:10]
assert lines[-1] == 'ဧကမူပြီး၏။', lines[-1]

segs = []

def cut(line, marker):
    idx = line.index(marker) + len(marker)
    return line[:idx], line[idx:]

# Line 1 (Pali 1-2): Pali 1 includes "bhikkhu ca" -> Burmese "ရဟန်းသည် လည်း"
a, b = cut(lines[0], 'ရဟန်းသည် လည်း')
segs.append(a); segs.append(b)

# Lines 2-13 (Pali 3-26): description clause ends at first "ရှိ၏၊"; "ရဟန်းသည်" belongs to action sentence
for i in range(1, 13):
    line = lines[i]
    assert line.count('ရှိ၏၊') == 1, ("line %d has %d occurrences" % (i, line.count('ရှိ၏၊')))
    a, b = cut(line, 'ရှိ၏၊')
    segs.append(a); segs.append(b)

# Line 14 (Pali 27-29)
line = lines[13]
m1 = 'ပဏ္ဍုက်ဟု ထင်မှတ်၍။ တိရစ္ဆာန်လည်းဟုတ်၏၊'
assert line.count(m1) == 1
idx1 = line.index(m1) + len(m1)
s27 = line[:idx1]
rest = line[idx1:]
assert rest.count('ရှိ၏၊') == 1, rest
idx2 = rest.index('ရှိ၏၊') + len('ရှိ၏၊')
s28 = rest[:idx2]
s29 = rest[idx2:]
segs.append(s27); segs.append(s28); segs.append(s29)

# Line 15 (Pali 30)
segs.append(lines[14])

# Put the paragraph newlines back at the ends of the segments that ended a line
line_end_idxs = [1, 3, 5, 7, 9, 11, 13, 15, 17, 19, 21, 23, 25, 28]
for i in line_end_idxs:
    segs[i] = segs[i] + '\n'

assert len(segs) == 30, len(segs)
assert all(s.strip() for s in segs), "empty segment found"
assert ''.join(segs) == text, "RECONSTRUCTION FAILED"

# n values: all 1, sum must equal 30 Pali sentences
ns = [1] * 30
assert sum(ns) == 30

# semantic spot checks
assert segs[0].endswith('ရဟန်းသည် လည်း')
assert segs[1].lstrip().startswith('မိန်းမ၏')
assert 'သံဃာဒိသိသ်' in segs[1]
assert segs[26].endswith('တိရစ္ဆာန်လည်းဟုတ်၏၊')
assert segs[27].lstrip().startswith('ယောက်ျားဟု')
assert 'ထုလ္လစ္စဉ်း' in segs[3] and 'ဒုက္ကဋ်' in segs[27+1]
assert segs[29] == 'ဧကမူပြီး၏။'

obj = {"align": [{"n": n, "text": t} for n, t in zip(ns, segs)]}
out = json.dumps(obj, ensure_ascii=False)
print("OK: 30 segments, reconstruction exact, sum(n)=%d" % sum(ns))
with open('_align_1058.json', 'w', encoding='utf-8') as f:
    f.write(out)
