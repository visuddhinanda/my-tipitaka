# -*- coding: utf-8 -*-
import json, re, unicodedata

orig = open('original.txt', encoding='utf-8').read().rstrip('\n')
lines = orig.split('\n')
assert len(lines) == 20, len(lines)

# offsets: start of each line in orig
off = []
pos = 0
for ln in lines:
    off.append(pos)
    pos += len(ln) + 1  # +1 for the '\n'
end = len(orig)

L19 = lines[18]
i19 = L19.find("ထို့ကြောင့် ''သာသနာတော်မှ ဆုံးရှုံးခြင်းသို့ ရောက်၏''ဟု ဆိုရ၏။")
assert i19 > 0, i19
L20 = lines[19]
iA = L20.find("ထိုပေါင်းသင်းခြင်းသည်")
assert iA > 0, iA
iB = L20[iA:].find("ထို့ကြောင့် ''ရဟန်းကောင်းတို့နှင့်")
assert iB > 0, iB

# contiguous cut points:
# seg1 = lines0-1            -> [off[0], off[2])
# seg2..seg17 = lines2..17   -> [off[k], off[k+1])
# seg18 = L19[:i19]          -> [off[18], off[18]+i19)
# seg19 = L19[i19:]          -> [off[18]+i19, off[19])
# seg20 = L20[:iA]           -> [off[19], off[19]+iA)
# seg21 = L20[iA:iA+iB]      -> [off[19]+iA, off[19]+iA+iB)
# seg22 = L20[iA+iB:]        -> [off[19]+iA+iB, end)
cuts = [off[0], off[2],
        off[3], off[4], off[5], off[6], off[7], off[8], off[9], off[10],
        off[11], off[12], off[13], off[14], off[15], off[16], off[17], off[18],
        off[18] + i19, off[19], off[19] + iA, off[19] + iA + iB, end]
assert len(cuts) == 23, len(cuts)

segs = [orig[cuts[k]:cuts[k+1]] for k in range(len(cuts) - 1)]
ns = [1, 1, 1, 1, 1, 2, 1, 1, 1, 2, 1, 1, 1, 1, 1, 1, 1, 1, 2, 1, 1, 2]
assert len(segs) == 22
assert sum(ns) == 26, sum(ns)
for i, s in enumerate(segs, 1):
    assert s.strip() != '', i

concat = ''.join(segs)
print('exact match :', concat == orig)
print('len orig    :', len(orig))
print('len concat  :', len(concat))

def norm(s):
    return re.sub(r'\s+', ' ', s.replace('\n', ' ')).strip()
print('norm match  :', norm(concat) == norm(orig))

if concat != orig:
    for k in range(min(len(concat), len(orig))):
        if concat[k] != orig[k]:
            print('first diff at', k)
            print('concat ctx:', repr(concat[max(0,k-25):k+25]))
            print('orig   ctx:', repr(orig[max(0,k-25):k+25]))
            break

# character counts for cross-check vs verifier's 2906
n_ws = sum(1 for c in orig if c in ' \n\t')
print('codepoints          :', len(orig))
print('whitespace chars    :', n_ws)
print('codepoints-no-ws    :', len(orig) - n_ws)
print('non-combining       :', sum(1 for c in orig if not unicodedata.combining(c)))
# grapheme clusters (UAX#29 approximation via regex module if available)
try:
    import regex
    print('grapheme clusters   :', len(regex.findall(r'\X', orig)))
except ImportError:
    print('grapheme clusters   : (regex module not available)')

for i, (n, s) in enumerate(zip(ns, segs), 1):
    print(i, 'n=%d' % n, 'len=%d' % len(s), repr(s[:36]))
