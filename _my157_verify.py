# -*- coding: utf-8 -*-
import json

with open("_my157_orig.txt", encoding="utf-8") as f:
    ORIG = f.read().rstrip("\n")

NORM = ORIG.replace("\n", " ")

# (n, text) — text slices of NORM, concatenated must equal NORM
SEGS = [
    (1, "၁၅၇။ တစ်ရံရောအခါ ရဟန်းတို့သည် ဒါယကာတစ်ယောက်၏ ကျောင်းသုံး 'ပရိဘောဂ' အိပ်ရာနေရာကို အခြားကျောင်း၌ အသုံးပြုကုန်၏၊ "),
    (2, "ထိုအခါ ထိုဒါယကာသည် ''အဘယ်ကြောင့် အသျှင်မြတ့်တို့သည် အခြားကျောင်း၏ အသုံးအဆောင် 'ပရိဘောဂ' ကို အခြား (ကျောင်း) ၌အသုံးပြုကုန်ဘိသနည်း''ဟု ကဲ့ရဲ့၏၊ ရှုတ်ချ၏၊ အပြစ်ပြပြောဆို၏၊ "),
    (1, "မြတ်စွာဘုရားအားဤအကြောင်းကို လျှောက်ထားကြ ကုန်၏။ "),
    (1, "ရဟန်းတို့ အခြား (ကျောင်း)၏ အသုံးအဆောင် 'ပရိဘောဂ' ကို အခြား (ကျောင်း) ၌ မသုံးစွဲအပ်၊ "),
    (1, "သုံးစွဲသော ရဟန်းအား ဒုက္ကဋ်အာပတ် သင့်၏ဟု (မိန့်တော်မူ၏)။ (၁၄၃) "),
    (1, "တစ်ရံရောအခါ ရဟန်းတို့သည် ဥပုသ်အိမ် (သိမ်) သို့လည်းကောင်း၊ စည်းဝေး 'ညီမူရာ' အရပ်သို့လည်းကောင်း ဆောင်ယူရန် တွေးတောမူ 'သံသယကုက္ကုစ္စ' ဖြစ်ကြ၍ မြေပေါ်၌ ထိုင်ကြရာ "),
    (1, "ကိုယ်နှင့် သင်္ကန်းတို့သည် မြေမှုန့်အလိမ်းလိမ်း ဖြစ်ကုန်၏၊ "),
    (1, "မြတ်စွာဘုရားအား ဤအကြောင်းကို လျှောက်ထားကြကုန်၏။ "),
    (1, "ရဟန်းတို့ အခိုက်အတန့်ဆောင်ယူရန်အလို့ငှါ ခွင့်ပြုတော်မူ၏ဟု (မိန့်တော်မူ၏)။ (၁၄၄) "),
    (1, "တစ်ရံရောအခါ စမ္ပာမြို့၌ ထုလ္လနန္ဒာ ရဟန်းမိန်းမ၏ အနီးနေတပည့် ရဟန်းမိန်းမသည် ထုလ္လနန္ဒာ၏အလုပ်အကျွေးအမျိုး 'ဒါယကာ' ထံသို့ သွား၍ "),
    (1, "''အသျှင်မ (ထုလ္လနန္ဒာ) သည် သုံးမျိုးစပ် ဆန်ပြုတ်၁ 'ယာဂု'ကို သောက်လိုပါသတတ်''ဟု အကျိုခိုင်း၍ ဆောင်ယူခဲ့ပြီးလျှင် မိမိကိုယ်တိုင် သုံးဆောင်၏၊ "),
    (2, "ထို (ထုလ္လနန္ဒာ) ရဟန်းမိန်းမသည် သိ၍ ထိုရဟန်းမိန်းမကို ''သင်သည် ရဟန်းမိန်းမ မဟုတ်တော့ပြီ''ဟုစွပ်စွဲ၏၊ "),
    (1, "ထိုရဟန်းမိန်းမအား တွေးတောမှု 'သံသယကုက္ကုစ္စ' ဖြစ်၏၊ "),
    (1, "ထို့နောက် ထိုရဟန်းမိန်းမသည်ရဟန်းမိန်းမတို့အား ဤအကြောင်းကို ပြန်ကြားပြောဆို၏၊ "),
    (1, "ရဟန်းမိန်းမတို့သည်ရဟန်းယောက်ျားတို့အား ဤအကြောင်းကို ပြန်ကြား ပြောဆိုကုန်၏၊ "),
    (1, "ရဟန်းယောက်ျားတို့သည် မြတ်စွာဘုရားအား ဤအကြောင်းကို လျှောက်ထားကြကုန်၏။ "),
    (1, "ရဟန်းတို့ ပါရာဇိကအာပတ် မသင့်၊ "),
    (1, "သိလျက် မဟုတ်မမှန် ပြောဆိုမှုကြောင့် ပါစိတ်အာပတ် သင့်၏ဟု (မိန့်တော်မူ၏)။ (၁၄၅) "),
    (1, "တစ်ရံရောအခါ ရာဇဂြိုဟ်မြို့၌ ထုလ္လနန္ဒာရဟန်းမိန်းမ၏ အနီးနေတပည့် ရဟန်းမိန်းမသည် ထုလ္လနန္ဒာ၏အလုပ်အကျွေးအမျိုး 'ဒါယကာ' ထံသို့ သွား၍ "),
    (1, "အသျှင်မ (ထုလ္လနန္ဒာ) သည် မုန့်ချိုလုံးကိုစားလိုပါသတတ်''ဟု အချက်ခိုင်း၍ ဆောင်ယူခဲ့ပြီးလျှင် မိမိကိုယ်တိုင် သုံးဆောင်၏၊ "),
    (2, "ထို (ထုလ္လနန္ဒာ) ရဟန်းမိန်းမသည် သိ၍ ထိုရဟန်း မိန်းမကို ''သင် ရဟန်းမိန်းမ မဟုတ်တော့ပြီ''ဟု စွပ်စွဲ၏၊ "),
    (1, "ထိုရဟန်းမိန်းမအား တွေးတောမှု 'သံသယကုက္ကုစ္စ' ဖြစ်၏။ပ။ ရဟန်းတို့ ပါရာဇိကအာပတ် မသင့်၊ "),
    (1, "သိလျက် မဟုတ်မမှန် ပြောဆိုမှုကြောင့် ပါစိတ်အာပတ် သင့်၏ဟု (မိန့်တော်မူ၏)။ (၁၄၆)"),
]

errors = []

# 1) concatenation must equal normalized original
joined = "".join(t for _, t in SEGS)
if joined != NORM:
    errors.append("CONCAT MISMATCH")
    # locate first diff
    for i, (a, b) in enumerate(zip(joined, NORM)):
        if a != b:
            errors.append(f"first diff at {i}: joined={joined[max(0,i-20):i+20]!r} norm={NORM[max(0,i-20):i+20]!r}")
            break
    if len(joined) != len(NORM):
        errors.append(f"length joined={len(joined)} norm={len(NORM)}")
else:
    print("concat OK")

# 2) sum of n == 26
total_n = sum(n for n, _ in SEGS)
print("total n =", total_n)
if total_n != 26:
    errors.append(f"total n {total_n} != 26")

# 3) no empty text
for idx, (n, t) in enumerate(SEGS):
    if not t:
        errors.append(f"empty text at {idx}")

# 4) paragraph grouping: map segments to pali sentence ranges and check single [xxx] per segment
# pali sentences 1..26 with their paragraph
para = [367]*6 + [368]*4 + [369]*10 + [370]*6
ranges = []
cur = 1
for n, _ in SEGS:
    ranges.append((cur, cur + n - 1))
    cur += n
for (a, b), (n, t) in zip(ranges, SEGS):
    if a > b:
        errors.append(f"bad range {a}-{b}")
    if len(set(para[a-1:b])) != 1:
        errors.append(f"segment covers multiple paragraphs: {a}-{b} -> {para[a-1:b]}")
print("ranges:", ranges)

if errors:
    print("ERRORS:")
    for e in errors:
        print(" -", e)
else:
    print("ALL CHECKS PASSED")
    # also verify each text is a substring of NORM (sanity)
    pos = 0
    ok = True
    for n, t in SEGS:
        if not NORM.startswith(t, pos):
            print("SUBSTRING FAIL at pos", pos)
            ok = False
            break
        pos += len(t)
    if ok:
        print("substring walk OK")

# write result json
data = {"align": [{"n": n, "text": t} for n, t in SEGS]}
with open("_my157_result.json", "w", encoding="utf-8") as f:
    json.dump(data, f, ensure_ascii=False)
print("wrote _my157_result.json, chars:", len(json.dumps(data, ensure_ascii=False)))
