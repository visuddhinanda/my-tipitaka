# -*- coding: utf-8 -*-
import json

ORIG = ("၄၄၇။ ထိုဥပါသိကာမသည် ''အသျှင့်ကို မာတုဂါမအား လျောင်းလျက် မေထုန်မှီဝဲသည်ကို အကျွန်ုပ်မြင်အပ်ပြီ''ဟု စွဲဆိုငြားအံ့၊ ထိုရဟန်းကလည်း ထိုလျောင်းခြင်းကို ဝန်ခံအံ့၊ အာပတ်ဖြင့် ဆုံးဖြတ်ရမည်။\n"
        "ထိုဥပါသိကာမသည် ''အသျှင့်ကို မာတုဂါမအား လျောင်းလျက် မေထုန်မှီဝဲသည်ကို အကျွန်ုပ်မြင်အပ်ပြီ''ဟု စွဲဆိုငြားအံ့၊ ထိုရဟန်းက မှန်၏ ငါသည် လျောင်း၏၊ သို့သော်လည်း မေထုန်ကိုကားမမှီဝဲ''ဟု ဆိုငြားအံ့၊ လျောင်းခြင်းဖြင့် ဆုံးဖြတ်ရမည်။\n"
        "ထိုဥပါသိကာမသည် ''အသျှင့်ကို မာတုဂါမအား လျောင်းလျက် မေထုန်မှီဝဲသည်ကို အကျွန်ုပ်မြင်အပ်ပြီ''ဟု စွဲဆိုငြားအံ့၊ ထိုရဟန်းက ''ငါသည် မလျောင်း စင်စစ်သော်ကား ထိုင်၏''ဟု ဆိုငြားအံ့၊ ထိုင်ခြင်းဖြင့် ဆုံးဖြတ်ရမည်။\n"
        "ထိုဥပါသိကာမသည် ''အသျှင်ကို မာတုဂါမအား လျောင်းလျက် မေထုန်မှီဝဲသည်ကို အကျွန်ုပ်မြင်အပ်ပြီ''ဟု စွဲဆိုငြားအံ့၊ ထိုရဟန်းက ''ငါသည် မလျောင်း စင်စစ်သော်ကား ရပ်၏''ဟု ဆိုငြားအံ့၊ မဆုံးဖြတ်ရ။")

data = json.load(open("/mnt/visuddhinanda/workspace/my-tipitaka/_align_1869.json", encoding="utf-8"))
segs = [a["text"] for a in data["align"]]
ns = [a["n"] for a in data["align"]]

ok = True
if any(not t for t in segs):
    print("FAIL: empty segment"); ok = False
if any(n < 1 for n in ns):
    print("FAIL: n < 1"); ok = False
if sum(ns) != 11:
    print("FAIL: sum n =", sum(ns), "!= 11"); ok = False
joined = "".join(segs)
if joined != ORIG:
    ok = False
    print("FAIL: concatenation differs from original")
    for i, (a, b) in enumerate(zip(ORIG, joined)):
        if a != b:
            print("first diff at", i, "orig:", repr(ORIG[max(0,i-15):i+15]), "joined:", repr(joined[max(0,i-15):i+15]))
            break
    print("len orig:", len(ORIG), "len joined:", len(joined))
else:
    print("OK: byte-exact reconstruction")
print("n values:", ns, "-> sum", sum(ns))
print("ALL PASS" if ok else "PROBLEMS FOUND")
