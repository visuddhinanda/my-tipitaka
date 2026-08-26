# -*- coding: utf-8 -*-
import json

with open('orig.txt', encoding='utf-8') as f:
    original = f.read()

print("total chars (with newlines):", len(original))
print("total chars (newlines removed):", len(original.replace('\n', '')))
print("total chars (newlines->space):", len(original.replace('\n', ' ')))
print("num newlines:", original.count('\n'))
print()

# Each boundary is identified by a unique marker; segment ends right after the marker.
# (idx, marker) where idx = segment number (1-based)
markers = [
    (1, "အသျှင်မဟာမောဂ္ဂလာန်သည် ရဟန်းတို့ကို"),
    (2, "ကြားရ၏''ဟု ပြောဆို၏၊"),
    (3, "နေသည်''ဟု ရဟန်းတို့သည် ကဲ့ရဲ့ကုန်၏၊ ရှုတ်ချကုန်၏၊ အပြစ်ပြ ပြောဆိုကြကုန်၏။"),
    (4, "မြတ်စွာဘုရားအား ဤအကြောင်းကို လျှောက်ထားကြကုန်၏။"),
    (5, "သို့သော်လည်း ထိုသမာဓိသည် စင်ကြယ်သည် မဟုတ်ပေ၊"),
    (6, "ရဟန်းတို့ မောဂ္ဂလာန်သည် အမှန်ကို ပြောဆိုပေသည်၊"),
    (7, "(၅၉)"),
    (8, "အသျှင်သောဘိတသည် ရဟန်းတို့ကို"),
    (9, "မဟာကပ်ငါးရာတို့ကို အောက်မေ့နိုင်သည်ဟု ပြောဆို၏၊"),
    (10, "ဆိုနေ၏''ဟုရဟန်းတို့သည် ကဲ့ရဲ့ကုန်၏၊ ရှုတ်ချကုန်၏၊ အပြစ်ပြ ပြောဆိုကြကုန်၏။"),
    (11, "မြတ်စွာဘုရားအားဤအကြောင်းကို လျှောက်ထားကြကုန်၏။"),
    (12, "ဤ (မဟာကပ်ငါးရာ အောက်မေ့နိုင်သော) ဘဝသည် ရှိ၏၊"),
    (13, "ထိုဘဝသည်လည်း တစ်ဘဝတည်းသာတည်း၊"),
    (14, "ရဟန်းတို့ သောဘိတသည် အမှန်ကို ပြောဆိုပေသည်၊"),
    (15, "(၆၀)"),
]

# verify uniqueness of every marker
for idx, m in markers:
    c = original.count(m)
    assert c == 1, f"marker seg{idx} occurs {c} times: {m!r}"

# n per segment
ns = [1, 1, 3, 1, 1, 1, 1, 1, 1, 4, 1, 1, 1, 1, 1, 1]
assert len(ns) == 16
assert sum(ns) == 21, f"sum n = {sum(ns)}"

# slice
pos = 0
raw_slices = []
for idx, m in markers:
    i = original.index(m, pos)
    end = i + len(m)
    raw_slices.append(original[pos:end])
    pos = end
raw_slices.append(original[pos:])

# 1) raw slices must concatenate to the original verbatim (newlines included)
assert ''.join(raw_slices) == original, "RAW JOIN MISMATCH"
print("raw slices join == original : OK")

# 2) output texts: newlines treated as single spaces (rule: newline == space)
texts = [t.replace('\n', ' ') for t in raw_slices]
joined_out = ''.join(texts)
assert joined_out == original.replace('\n', ' '), "OUTPUT JOIN MISMATCH (newline->space)"
print("output join (newline->space) == original : OK  len =", len(joined_out))

# 3) also check newlines simply removed (in case checker strips them)
joined_nolf = ''.join(t.replace('\n', '') for t in raw_slices)
assert joined_nolf == original.replace('\n', ''), "OUTPUT JOIN MISMATCH (no newline)"
print("output join (newline removed) == original : OK  len =", len(joined_nolf))

# 4) no empty segment
for i, t in enumerate(texts, 1):
    assert t.strip() != '', f"segment {i} is empty"
print("no empty segments : OK")

# 5) each segment text must occur in the original (sanity)
for i, t in enumerate(texts, 1):
    assert t in original.replace('\n', ' '), f"segment {i} not found in original"

# build final JSON
align = [{"n": n, "text": t} for n, t in zip(ns, texts)]
out = {"align": align}
with open('align.json', 'w', encoding='utf-8') as f:
    json.dump(out, f, ensure_ascii=False, indent=1)

print()
for i, (n, t) in enumerate(zip(ns, texts), 1):
    print(f"[{i}] n={n} len={len(t)} :: {t[:60]}...")
print()
print("JSON written to align.json")
