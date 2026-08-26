# -*- coding: utf-8 -*-
import json

with open('tmp_orig_2219.txt', encoding='utf-8') as f:
    orig = f.read().rstrip('\n')

norm = orig.replace('\n', ' ')

# Boundary markers, in order; each marks the END of one piece (inclusive).
markers = [
    'နေတော်မူသောအခါ',          # end of piece 1 (s1)
    'ဖြစ်ပေါ်ကုန်၏၊',            # end of piece 2 (s2)
    'သွား၏။',                    # end of piece 3 (s3)
    'ပြက်ရယ်ပြောင်လှောင်ကြကုန်၏၊',  # end of piece 4 (s4-6)
    'ဖြစ်လေ၏၊',                 # end of piece 5 (s7)
    'ပစ်ချလိုက်၏။',              # end of piece 6 (s8)
    'မေးကြကုန်၏။',               # end of piece 7 (s9-10)
    '(ဆို၏)။',                   # end of piece 8 (s11)
    '(မေးကြ ပြန်ရာ)။',           # end of piece 9 (s12)
    '(ဆို၏)။',                   # end of piece 10 (s13)
    'ပြောဆိုကြကုန်၏၊',           # end of piece 11 (s14-15)
    'မေးမြန်းတော်မူ၏။',          # end of piece 12 (s16)
    '(လျှောက်၏)။',               # end of piece 13 (s17)
    'ဆောင်လာဘိသနည်း၊',           # end of piece 14 (s18)
]

ns = [1, 1, 1, 3, 1, 1, 2, 1, 1, 1, 2, 1, 1, 1, 1]

pieces = []
start = 0
for m in markers:
    pos = norm.find(m, start)
    assert pos != -1, 'marker not found: %r' % m
    end = pos + len(m)
    pieces.append(norm[start:end])
    start = end
pieces.append(norm[start:])  # piece 15 (s19)

assert len(pieces) == len(ns) == 15
joined = ''.join(pieces)
assert joined == norm, 'CONCAT MISMATCH'
assert sum(ns) == 19, 'n sum != 19'

# print pieces for eyeball check
for i, (p, n) in enumerate(zip(pieces, ns), 1):
    print(i, 'n=', n, '|', p[:60], '...' if len(p) > 60 else '')

align = [{'n': n, 'text': p} for p, n in zip(pieces, ns)]
with open('tmp_align_2219.json', 'w', encoding='utf-8') as f:
    json.dump({'align': align}, f, ensure_ascii=False)
print('\nJSON written. Verify pieces concatenate back to original:',
      joined == norm)
