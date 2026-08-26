# -*- coding: utf-8 -*-
"""Verification of the [1880] cs_para alignment: every character of the Burmese
source is preserved, in order; n-values sum to the number of Pali sentences (16)."""
import json, re, sys

with open("_orig_1880.txt", encoding="utf-8") as f:
    orig = f.read()

# n = number of Pali sentences covered; text = contiguous slice of the Burmese source
segs = [
    (1, "၄၅၂။ ဘုန်းတော်ကြီးသော မြတ်စွာဘုရားသည် သာဝတ္ထိမြို့ အနာထပိဏ်သူဌေး၏ အရံဖြစ်သောဇေတဝန်ကျောင်း၌ သီတင်းသုံးနေတော်မူသောအခါ"),
    (2, " အသျှင်ဥဒါယီသည် မြတ်စွာဘုရားသည် ''မာတုဂါမနှင့်အတူ တစ်ယောက်ချင်းချင်း မေထုန်မှုကို ပြုခြင်းငှါ အသင့်ဖြစ်သော အကာအရံရှိသော ဆိတ်ကွယ်ရာ၌ထိုင်နေခြင်းကို ပယ်တော်မူအပ်ပြီ''ဟု ထိုသတို့သမီးနှင့်ပင်လျှင် အတူ တစ်ယောက်ချင်းချင်း ဆိတ်ကွယ်ရာ၌ အခါအားလျော်စွာ စကားပြော တရားဟောလျက် ထိုင်နေ၏။"),
    (1, " နှစ်ကြိမ်မြောက်လည်း မိဂါရမာတာမည်သော ဝိသာခါသည် ဖိတ်အပ်သည် ဖြစ်၍ ထိုအမျိုးသို့ သွား၏၊"),
    (1, " မိဂါရမာတာမည်သော ဝိသာခါသည် သတို့သမီးနှင့် အတူ တစ်ယောက်ချင်းချင်း ဆိတ်ကွယ်ရာ၌ထိုင်နေသော အသျှင်ဥဒါယီကို မြင်၏၊"),
    (1, " မြင်ပြီးသော် အသျှင်ဥဒါယီကို-"),
    (1, " ''အသျှင်ဘုရား အသျှင်သည်မာတုဂါနှင့် အတူ တစ်ယောက်ချင်းချင်း ဆိတ်ကွယ်ရာ၌ ထိုင်နေ၏၊ ဤအမှုသည် မလျော်ပါ၊ မသင့်တင့်ပါ၊"),
    (1, " အသျှင်ဘုရား အသျှင်သည် ထိုမေထုန်အကျင့်ကို အလိုရှိမည် မဟုတ်ပါ၊ သို့သော်လည်းမကြည်ညိုသူ လူတို့ကို ယုံကြည်စေရန် ခဲယဉ်းပါကုန်၏''ဟု ဆို၏၊"),
    (1, " အသျှင်ဥဒါယီသည် မိဂါရမာတာမည်သော ဝိသာခါက ဤသို့ ဆိုအပ်လျက် မနာယူချေ၊"),
    (1, " ထိုအခါ မိဂါရမာတာမည်သော ဝိသာခါသည် ထွက်သွား၍ ရဟန်းတို့အား ဤအကြောင်းကို လျှောက်၏။"),
    (2, " အလိုနည်းသော ရဟန်းတို့သည် ''အသျှင်ဥဒါယီသည် မာတုဂါမနှင့် အတူ တစ်ယောက်ချင်းချင်းဆိတ်ကွယ်ရာ၌ အဘယ့်ကြောင့် ထိုင်နေဘိနည်း''ဟု ကဲ့ရဲ့ကုန်၏၊ ရှုတ်ချကုန်၏၊ အပြစ်ပြ ပြောဆိုကြကုန်၏။"),
    (1, " ထိုအခါ ထိုရဟန်းတို့သည် အသျှင်ဥဒါယီကို များစွာသော အကြောင်းဖြင့် ကဲ့ရဲ့ပြစ်တင်ကြပြီးလျှင် မြတ်စွာဘုရားအား ဤအကြောင်းကို လျှောက်ကြကုန်၏။ပ။ ''ဥဒါယီ သင်သည် မာတုဂါမနှင့်အတူ တစ်ယောက်ချင်းချင်း ဆိတ်ကွယ်ရာ၌ ထိုင်နေ၏ဟူသည်မှန်သလော''ဟု စိစစ် မေးမြန်းတော်မူ၏။"),
    (1, " မှန်ပါသည် မြတ်စွာဘုရားဟု (လျှောက်၏)။"),
    (1, " ဘုန်းတော်ကြီးသော မြတ်စွာဘုရားသည် ကဲ့ရဲ့တော်မူ၏။ပ။ (မဂ်ဖိုလ်မှ) အချည်းနှီးဖြစ်သောယောက်ျား သင်သည် မာတုဂါမနှင့်အတူ တစ်ယောက်ချင်းချင်း ဆိတ်ကွယ်ရာ၌ အဘယ့်ကြောင့် ထိုင်နေဘိနည်း၊"),
    (1, " (မဂ်ဖိုလ်မှ) အချည်းနှီးဖြစ်သော ယောက်ျား ဤ (သင်ပြုမိသော အမှု) သည် မကြည်ညိုသေးသော သူတို့အား ကြည်ညိုစေခြင်းငှါလည်းကောင်း။ပ။ ရဟန်းတို့ ဤသို့လျှင် ဤသိက္ခာပုဒ်တော်ကို ပြကြကုန်လော့။"),
]

texts = [t for _, t in segs]
joined = "".join(texts)
norm = lambda s: re.sub(r"\s+", "", s)

ok = True
# Check 1: no character lost, no reordering (whitespace-insensitive)
if norm(joined) != norm(orig):
    ok = False
    print("FAIL: character sequence differs")
    a, b = norm(joined), norm(orig)
    for i, (x, y) in enumerate(zip(a, b)):
        if x != y:
            print("first diff at", i, repr(a[i-20:i+20]), "VS", repr(b[i-20:i+20]))
            break
    print("len joined:", len(a), "len orig:", len(b))
else:
    print("OK: whitespace-stripped reconstruction identical to original (chars preserved, order preserved)")

# Check 2: newline-as-space reconstruction identical (ignore the file's trailing newline)
if orig.rstrip("\n").replace("\n", " ") == joined:
    print("OK: exact reconstruction with newlines treated as spaces")
else:
    ok = False
    print("FAIL: newline-as-space reconstruction differs")

# Check 3: sum of n == 16 Pali sentences
total_n = sum(n for n, _ in segs)
if total_n == 16:
    print("OK: sum(n) =", total_n, "(16 Pali sentences)")
else:
    ok = False
    print("FAIL: sum(n) =", total_n)

# Check 4: no empty texts
if all(t for _, t in segs):
    print("OK: no empty texts")
else:
    ok = False
    print("FAIL: empty text present")

if not ok:
    sys.exit(1)

out = {"align": [{"n": n, "text": t} for n, t in segs]}
with open("_align_1880.json", "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=1)
print("wrote _align_1880.json")
