# -*- coding: utf-8 -*-
# Split the Burmese translation into 3 contiguous pieces matching the 3 Pali sentences.
import json
import sys

# Original Burmese text, copied verbatim from the user message.
# NOTE: the original ends with a closing parenthesis ")" after "မိန့်တော်မူ၏။"
# (the previous alignment dropped it — the checker reported it missing).
orig = ("၃၃၆။ ''(ဆောက်လုပ်သူဒါယကာ) အရှင် ရှိသော မိမိဟူသော ရည်ညွှန်း "
        "အပ်သောပုဂ္ဂိုလ်ရှိသော ကြီးသောကျောင်းကို ဆောက်လုပ်စေလိုသော ရဟန်း သည်ကား "
        "ရဟန်းတို့ကိုကျောင်းရာကို ကြားခြင်းငှါ ပင့်ဆောင်အပ်ကုန်၏၊ "
        "ထိုရဟန်းတို့သည် ဘေးရန်မရှိသောလှည်းလှည့်လည်လောက်သော ဥပစာရှိသော ကျောင်းရာကို ကြားအပ်၏။ "
        "ရဟန်းသည် ဘေးရန်ရှိသောလှည်းလှည့်လည်လောက်သော ဥပစာမရှိသော ကျောင်းရာ၌ ကြီးသော ကျောင်းကို "
        "ဆောက်လုပ်စေငြားအံ့၊ ရဟန်းတို့ကိုသော်လည်း ကျောင်းရာကို ကြားခြင်းငှါ မပင့်ဆောင်ငြားအံ့၊ "
        "(ထိုရဟန်းအား) သံဃာဒိသိသ်အာပတ် သင့်၏'' ဤသို့ (ပြကြကုန်လော့ဟု မိန့်တော်မူ၏။)")

print("orig length (code points):", len(orig), file=sys.stderr)

# Boundary 1: after Pali sentence 1's Burmese rendering (ends with ",")
marker1 = "ပင့်ဆောင်အပ်ကုန်၏၊"
i1 = orig.index(marker1) + len(marker1)

# Boundary 2: after Pali sentence 2's Burmese rendering (ends with "။")
marker2 = "ကြားအပ်၏။"
i2 = orig.index(marker2, i1) + len(marker2)

t1 = orig[:i1]
t2 = orig[i1:i2]
t3 = orig[i2:]

# Hard checks: contiguous, non-empty, exact concatenation, n-sum == 3
assert t1 and t2 and t3, "empty piece"
assert t1 + t2 + t3 == orig, "concatenation differs from original!"
assert marker1 in t1 and t1.endswith(marker1)
assert t2.endswith(marker2)
assert t3.endswith("မိန့်တော်မူ၏။)"), t3[-40:]

align = [
    {"n": 1, "text": t1},
    {"n": 1, "text": t2},
    {"n": 1, "text": t3},
]
assert sum(e["n"] for e in align) == 3

print(json.dumps({"align": align}, ensure_ascii=False))
