# -*- coding: utf-8 -*-
# Rebuild alignment for cs_para 73 from the AUTHORITATIVE Burmese text
# (data/tasks/01_vinaya_01.jsonl -> mm), slicing exact substrings so that
# concatenation reproduces the original byte-for-byte (newlines as spaces).
import json, sys

# ---- load authoritative text ----
mm = None
for line in open('data/tasks/01_vinaya_01.jsonl', encoding='utf-8'):
    d = json.loads(line)
    if d['cs_para'] == 73:
        mm = d['mm']
        assert d['n_sent'] == 29
        break
assert mm is not None
lines = mm.split('\n')
assert len(lines) == 9, len(lines)

# ---- semantic split markers per paragraph line ----
# each entry: list of marker strings; the fragment ends right after the marker.
# For P7 the marker occurs 4 times -> use the LAST occurrence.
markers = [
    ['မှီဝဲလေ၏။'],                      # L1 (၃၁): sents 1,2
    ['မှီဝဲလေ၏။'],                      # L2 (၃၂): sents 3,4
    ['မှီဝဲလေ၏။'],                      # L3 (၃၃): sents 5,6+7
    ['အင်္ဂါဇာတ်ကို သွင်း၏။'],          # L4 (၃၄): sents 8,9
    ['အင်္ဂါဇာတ်ကို သွင်း၏။'],          # L5 (၃၅): sents 10,11+12
    ['စိတ်ဖြစ်နေ၏။', 'စွန့်ပစ်ထားရာ', 'နေကုန်၏။', "'သွင်း၏'၊"],  # L6 (၃၆)
    ['မှီဝဲ၏။ပ။'],                      # L7 (၃၇-၄၀): last occurrence
    ['ပျက်နေ၏၊', 'မှီဝဲလေ၏။ပ။', 'လျှောက်ထားကြကုန်၏၊'],  # L8 (၄၁)
    ['ဖြစ်၏။'],                          # L9 (၄၂)
]
# n values for the fragments of each line, in order
ns = [
    [1, 1],
    [1, 1],
    [1, 2],
    [1, 1],
    [1, 2],
    [1, 1, 1, 1, 2],
    [1, 1],
    [1, 2, 1, 1],
    [2, 2],
]

frags = []
for ln, line in enumerate(lines):
    ms = markers[ln]
    nline = ns[ln]
    assert len(ms) + 1 == len(nline), (ln, len(ms), len(nline))
    pos = 0
    parts = []
    for m in ms:
        idx = line.find(m, pos)
        assert idx >= 0, (ln, m, pos)
        if ln == 6 and ms == ['မှီဝဲ၏။ပ။']:
            idx = line.rfind(m)
            assert idx >= 0
        end = idx + len(m)
        parts.append(line[pos:end])
        pos = end
    parts.append(line[pos:])          # last fragment of the line
    if ln < 8:
        parts[-1] = parts[-1] + ' '   # paragraph newline -> space
    for p, n in zip(parts, nline):
        frags.append({'n': n, 'text': p})

# ---- verification (mirroring the checker) ----
def chk(cond, msg):
    print(('PASS ' if cond else 'FAIL ') + msg)
    if not cond:
        sys.exit(1)

joined = ''.join(f['text'] for f in frags)
norm = mm.replace('\n', ' ')
chk(joined == norm, 'joined == mm with newlines->spaces')
chk(len(joined) == len(norm), 'equal length (%d)' % len(norm))
s_join = ''.join(joined.split())
s_mm = ''.join(mm.split())
chk(s_join == s_mm, 'whitespace-stripped equality')
chk(len(s_join) == 2310, 'stripped length == 2310 (got %d)' % len(s_join))
chk(sum(f['n'] for f in frags) == 29, 'sum(n) == 29 (got %d)' % sum(f['n'] for f in frags))
chk(len(frags) == 23, '23 fragments (got %d)' % len(frags))
chk(all(f['text'].strip() != '' for f in frags), 'every fragment non-empty')
chk(all('\n' not in f['text'] for f in frags), 'no fragment contains a newline')
# kukkucca spellings sanity: P6 & P7 must be the standard ကုက္ကု form
for i in (14, 16):  # 0-based: fragments 15 and 17
    t = frags[i]['text']
    chk('သံသယကုက္ကုစ္စ' in t, 'fragment %d uses သံသယကုက္ကုစ္စ' % (i + 1))

out = json.dumps({'align': [{'n': f['n'], 'text': f['text']} for f in frags]},
                 ensure_ascii=False)
with open('_align_73_fixed.json', 'w', encoding='utf-8') as fh:
    fh.write(out)
print('JSON written, bytes:', len(out.encode('utf-8')))
print(out)
