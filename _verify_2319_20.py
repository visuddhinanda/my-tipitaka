# -*- coding: utf-8 -*-
# Verify alignment for cs_para [2319]/[2320] (Pattakamma sikkhapada).
# Strategy: transcribe the original Burmese once; slice segments verbatim at
# cut-point markers; check concatenation == original (newlines -> spaces).

ORIG = (
"၆၁၁။ ထိုအခါ ဆဗ္ဗဂ္ဂီရဟန်းတို့သည် မြတ်စွာဘုရားသည် ''သပိတ်ပျောက်သော ရဟန်းအားသော်လည်းကောင်း၊ သပိတ်ကွဲသော ရဟန်းအားသော်လည်းကောင်း သပိတ်ကို တောင်းခြင်းငှါ ခွင့်ပြုတော်မူ၏''ဟု အနည်းငယ်မျှသော အကွဲဖြင့်လည်းကောင်း၊ အနည်းငယ်မျှသော အက်ကြောင်းဖြင့်လည်းကောင်း၊ ခြစ်မိကာမျှဖြင့်လည်းကောင်း များစွာသော သပိတ်တို့ကို တောင်းကုန်၏။\n"
"ထိုအခါ ထိုအိုးထိန်းသည်သည် ရဟန်းတို့အတွက် ရှေးနည်းတူပင် များစွာသော သပိတ်တို့ကိုလုပ်ရသည် ဖြစ်၍ အခြား အရောင်းအဝယ်ဆိုင်ရာ (အိုးခွက်) ဘဏ္ဍာကို လုပ်ခြင်းငှါ မတတ်နိုင်တော့ပေ၊ မိမိကိုယ်တိုင်လည်း မမျှတ၊ ထိုသူ၏ သားမယားတို့လည်း ပင်ပန်းကြကုန်၏။\n"
"လူတို့သည် ရှေးနည်းတူပင် ''သာကီဝင်မင်းသား ဘုရားအနွယ်တော် ဖြစ်သော ရဟန်းတို့သည် အတိုင်းအရှည်ကို မသိကြဘဲ များစွာသော သပိတ်တို့ကို အဘယ့်ကြောင့် တောင်းကုန်ဘိသနည်း၊ ဤအိုးထိန်းသည်သည် ဤရဟန်းတို့အတွက် များစွာသော သပိတ်တို့ကို လုပ်ရသည်ဖြစ်၍ အခြားအရောင်းအဝယ်ဆိုင်ရာ (အိုးခွက်) ဘဏ္ဍာကို လုပ်ခြင်းငှါ မတတ်နိုင်တော့ပေ၊ မိမိကိုယ်တိုင်လည်း မမျှတ၊ ထိုသူ၏ သားမယားတို့သည်လည်း ပင်ပန်းကြကုန်၏''ဟု ကဲ့ရဲ့ကုန်၏၊ ရှုတ်ချကုန်၏၊ အပြစ်ပြပြောဆိုကြ ကုန်၏။ ရဟန်းတို့သည် ကဲ့ရဲ့ ရှုတ်ချ အပြစ်ပြ ပြောဆိုကြသော ထိုလူတို့၏ စကားကိုကြားကြသည် သာတည်း။\n"
"အလိုနည်းသော ရဟန်းတို့သည် ''ဆဗ္ဗဂ္ဂီရဟန်းတို့သည် အနည်းငယ်မျှသော အကွဲဖြင့်လည်းကောင်း၊ အနည်းငယ်မျှသော အက်ကြောင်းဖြင့်လည်းကောင်း၊ ခြစ်မိကာမျှဖြင့်လည်းကောင်း၊ များစွာသောသပိတ်တို့ကို အဘယ့်ကြောင့် တောင်းကုန်ဘိသနည်း''ဟု ကဲ့ရဲ့ကုန်၏၊ ရှုတ်ချကုန်၏၊ အပြစ်ပြ ပြောဆိုကြကုန်၏။\n"
"ထိုအခါ ထိုရဟန်းတို့သည် ဆဗ္ဗဂ္ဂီရဟန်းတို့ကို များစွာသော အကြောင်းဖြင့် ကဲ့ရဲ့ပြစ်တင်ကြပြီးလျှင် မြတ်စွာဘုရားအား ဤအကြောင်းကို လျှောက်ကြကုန်၏။ပ။\n"
"''ရဟန်းတို့ သင်တို့သည် အနည်းငယ်မျှသော အကွဲဖြင့်လည်ကောင်း၊ အနည်းငယ်မျှသော အက်ကြောင်းဖြင့်လည်းကောင်း၊ ခြစ်မိကာမျှဖြင့်လည်းကောင်း များစွာသော သပိတ်တို့ကို တောင်းကြကုန်၏ဟူသည် မှန်သလော''ဟု စိစစ် မေးမြန်းတော်မူ၏။\n"
"မှန်ပါသည် မြတ်စွာဘုရားဟု (လျှောက်ကြကုန်၏)။\n"
"ဘုန်းတော်ကြီးသော မြတ်စွာဘုရားသည် ကဲ့ရဲ့တော်မူ၏။ပ။ (မဂ်ဖိုလ်မှ) အချည်းနှီးဖြစ်သောယောက်ျားတို့ သင်တို့သည် အနည်းငယ်မျှသော အကွဲဖြင့်လည်းကောင်း၊ အနည်းငယ်မျှသော အက်ကြောင်းဖြင့်လည်းကောင်း၊ ခြစ်မိကာမျှဖြင့်လည်းကောင်း များစွာသော သပိတ်တို့ကို အဘယ့်ကြောင့်တောင်းကြကုန်ဘိသနည်း၊ (မဂ်ဖိုလ်မှ) အချည်းနှီးဖြစ်သော ယောက်ျားတို့ ဤ (သင်တို့ပြုမိသောအမှု) သည် မကြည်ညိုသေးသော သူတို့အား ကြည်ညိုစေခြင်းငှါလည်းကောင်း။ပ။\n"
"ရဟန်းတို့ ဤသို့လျှင် ဤသိက္ခာပုဒ်တော်ကို ပြကြကုန်လော့။"
)

# end-of-segment markers, in order; each segment ends right after its marker
ends = [
    "ဆဗ္ဗဂ္ဂီရဟန်းတို့သည်",          # 1 (Pali 1: time + subject)
    "တောင်းကုန်၏။",                    # 2 (Pali 2)
    "ပင်ပန်းကြကုန်၏။",                # 3 (Pali 3)
    "အပြစ်ပြပြောဆိုကြ ကုန်၏။",        # 4 (Pali 4-6)
    "သာတည်း။",                         # 5 (Pali 7)
    "ပြောဆိုကြကုန်၏။",                # 6 (Pali 8-9)
    "မေးမြန်းတော်မူ၏။",               # 7 (Pali 10)
    "(လျှောက်ကြကုန်၏)။",              # 8 (Pali 11)
    "ကြည်ညိုစေခြင်းငှါလည်းကောင်း။ပ။",  # 9 (Pali 12)
]
ns = [1, 1, 1, 3, 1, 2, 1, 1, 1, 1]  # 10 entries; Pali sentences total = 13

# locate cut points (sequential search)
pos = 0
cuts = []
for m in ends:
    i = ORIG.find(m, pos)
    assert i != -1, "marker not found: %r" % m
    cuts.append(i + len(m))
    pos = i + len(m)
cuts.append(len(ORIG))

# build segments by slicing the original verbatim
segs = []
prev = 0
for c in cuts:
    segs.append(ORIG[prev:c])
    prev = c

assert len(segs) == len(ns) == 10, "segment count mismatch"
assert sum(ns) == 13, "sum of n must equal number of Pali sentences (13)"

# normalize newlines -> spaces in segments and in original
norm_segs = [s.replace("\n", " ") for s in segs]
norm_orig = ORIG.replace("\n", " ")

full = "".join(norm_segs)
print("num segments:", len(segs))
print("sum n:", sum(ns))
print("empty texts:", [i for i, s in enumerate(norm_segs) if not s.strip()])
print("original chars (with newlines):", len(ORIG))
print("original chars (normalized):", len(norm_orig))
print("concatenation chars:", len(full))
print("concatenation == normalized original:", full == norm_orig)

if full != norm_orig:
    for i, (a, b) in enumerate(zip(full, norm_orig)):
        if a != b:
            print("first diff at index", i)
            print("  full:", repr(full[max(0, i-30):i+30]))
            print("  orig:", repr(norm_orig[max(0, i-30):i+30]))
            break
    raise SystemExit(1)

import json
out = {"align": [{"n": n, "text": t} for n, t in zip(ns, norm_segs)]}
with open("_align_2319_20.json", "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False)
print("OK ->", json.dumps(out, ensure_ascii=False))
