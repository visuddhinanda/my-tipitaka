# -*- coding: utf-8 -*-
import json, sys

with open("bmy_orig.txt", encoding="utf-8") as f:
    raw = f.read()

# normalize line breaks between blocks to spaces (allowed by the task)
orig = raw.replace("\n", " ").strip()

# boundary markers: cut BEFORE each marker, in order
markers = [
    "မေတ္တိယ ဘုမ္မဇက ရဟန်းတို့သည် ဂိဇ္ဈကုဋ်",          # start of seg 2 (Pali 2)
    "မြင်ပြီးနောက်",                                       # start of seg 3 (Pali 3-8)
    "ထို (မေတ္တိယ ဘုမ္မဇက) ရဟန်းတို့သည် ထိုဆိတ်ဖို",   # start of seg 4 (Pali 9)
    "ထိုဆိတ်မကိုမေတ္တိယာ ဘိက္ခုနီမ",                     # start of seg 5 (Pali 10)
    "ထို (မေတ္တိယ ဘုမ္မဇက) ရဟန်းတို့သည် ရဟန်းတို့အား", # start of seg 6 (Pali 11-13)
    "ရဟန်းတို့သည် ''ငါ့သျှင်တို့ ဤသို့ မပြောဆို",      # start of seg 7 (Pali 14-16)
    "ထိုအခါ ထိုရဟန်းတို့သည် မြတ်စွာဘုရားအား",          # start of seg 8 (Pali 17)
    "ထိုအခါမြတ်စွာဘုရားသည်",                             # start of seg 9 (Pali 18-19)
    "မြတ်စွာဘုရား အကျွန်ုပ်ကို",                          # start of seg 10 (Pali 20) [1st]
    "နှစ်ကြိမ်မြောက်လည်း",                                 # start of seg 11 (Pali 21-22)
    "မြတ်စွာဘုရား အကျွန်ုပ်ကို",                          # start of seg 12 (Pali 23) [2nd]
    "ဒဗ္ဗ ပညာရှိတို့သည်",                                 # start of seg 13 (Pali 24)
    "အကယ်၍ သင်သည် ပြုအပ်သည်ဖြစ်အံ့",                   # start of seg 14 (Pali 25)
    "အသျှင်ဘုရား အကျွန်ုပ်သည်",                          # start of seg 15 (Pali 26)
    "ထိုအခါ မြတ်စွာဘုရားသည် ရဟန်းတို့",                # start of seg 16 (Pali 27-28)
    "နေရာမှ ထ၍ ကျောင်းသို့",                              # start of seg 17 (Pali 29)
    "ထိုအခါ ထိုရဟန်းတို့သည် မေတ္ထိယ",                   # start of seg 18 (Pali 30)
    "ရဟန်းတို့သည် စိစစ်မေးမြန်းအပ်ကုန်သော်",           # start of seg 19 (Pali 31)
    "ငါ့သျှင်တို့ သင်တို့သည်",                             # start of seg 20 (Pali 32)
    "မှန်ပေသည် ငါ့သျှင်တို့ဟု",                           # start of seg 21 (Pali 33)
    "အလိုနည်းသော ရဟန်းတို့သည်",                          # start of seg 22 (Pali 34-35)
    "ထိုအခါ ထိုရဟန်းတို့သည် မေတ္တိယ ဘုမ္မဇကရဟန်းတို့ကို များစွာသော",  # start of seg 23 (Pali 36)
    "မှန်ပါသည် မြတ်စွာဘုရားဟု",                          # start of seg 24 (Pali 37)
    "ဘုန်းတော်ကြီးသော မြတ်စွာဘုရားသည် ကဲ့ရဲ့တော်မူ၏",  # start of seg 25 (Pali 38)
    "ရဟန်းတို့ ဤသို့လျှင် ဤသိက္ခာပုဒ်တော်ကို",         # start of seg 26 (Pali 39)
]

n_vals = [1,1,6,1,1,3,3,1,2,1,2,1,1,1,1,2,1,1,1,1,1,2,1,1,1,1]

# split
segments = []
pos = 0
for m in markers:
    idx = orig.find(m, pos)
    if idx == -1:
        print("MARKER NOT FOUND:", m, file=sys.stderr)
        sys.exit(1)
    segments.append(orig[pos:idx])
    pos = idx
segments.append(orig[pos:])

# verification
joined = "".join(segments)
if joined != orig:
    # locate first diff
    for i, (a, b) in enumerate(zip(joined, orig)):
        if a != b:
            print("MISMATCH at char", i, repr(joined[i-30:i+30]), "VS", repr(orig[i-30:i+30]), file=sys.stderr)
            break
    print("LENGTHS:", len(joined), len(orig), file=sys.stderr)
    sys.exit(1)

assert sum(n_vals) == 39, sum(n_vals)
assert len(n_vals) == len(segments)
for s in segments:
    assert s.strip() != "", "empty segment"

print("OK: %d segments, n sum = %d" % (len(segments), sum(n_vals)))
for i, (s, n) in enumerate(zip(segments, n_vals)):
    print("--- seg %d (n=%d, len=%d)" % (i + 1, n, len(s)))
    print(s)

with open("align_result.json", "w", encoding="utf-8") as f:
    json.dump({"align": [{"n": n, "text": t} for n, t in zip(n_vals, segments)]}, f, ensure_ascii=False)
print("\nJSON written.")
