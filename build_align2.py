# -*- coding: utf-8 -*-
import json

# Original Burmese text, line by line (as given in the prompt)
L = []
L.append("၂၂၂။ အထင်ကြီးခြင်း 'ရနိုးခြင်း'ဖြင့် မဝါကြွားလိုသော ရဟန်း၊ (သည်းခြေပျက်၍) ရူးသော ရဟန်း၊ (ဘီလူးဖမ်း၍) စိတ်ပျံ့လွင့်သော ရဟန်း၊ ဝေဒနာဖိစီးသော ရဟန်း၊ အစလက်ဦးလွန်ကျူးသောရဟန်းအား အာပတ် မသင့်၊")
L.append("၁။ ပေယျာလ-စာပိုဒ်၌မြှုပ်ထားခြင်း။")
L.append("အထင်ကြီးခြင်း 'ရနိုးခြင်း' တော၌ ဆွမ်းခံခြင်း ဥပဇ္ဇျာယ်ဆရာ ဣရိယာပုတ် သံယောဇဉ်ဆိတ်ကွယ်ရာ၌ တရားထူးများ ကျောင်း လုပ်ကျွေးခြင်း။")
L.append("မခဲယဉ်း လုံ့လဝီရိယ ထို့ပြင် ငါ့သျှင်တို့ သေမင်းမှ မကြောက် စိတ်နှလုံး မသာယာသူသည်ကြောက်သည်၊ ကောင်းစွာ အားထုတ်ခြင်း အားထုတ်မှုဖြင့် နှစ်သိမ့်ခြင်း ထို့ပြင် ဝေဒနာကို သည်းခံခြင်းနှစ်မျိုး။")
L.append("ပုဏ္ဏားဝတ္ထုငါးပုဒ် အရဟတ္တဖိုလ်ကို ဖြေဆိုသော ရဟန်းသုံးပါး အိမ်ရာတည်ထောင် လူတို့ဘောင်ကာမဂုဏ်တို့ကို ပိတ်ဆို့အပ်ပြီ၊ မွေ့လျော်ခြင်း ထို့ပြင် ဖဲသွားပြီ။")
L.append("အရိုးစု သားတစ် နွားသတ်ယောက်ျား နှစ်ယောက် အသားတုံး ငှက်မုဆိုး အရေမရှိ ဆိတ်သတ်သမား သန်လျက် ဝက်ထိုးသမား လှံ သားမုဆိုး မြှား ညှဉ်းဆဲသူ (ပါးကွပ်) အပ် ရထားထိန်း။")
L.append("အကြင် အပ်ဖြင့် ချုပ်အပ်၏၊ ထို အပ်သည် ကုန်းတိုက်သူ မည်၏၊ ရပ်ရွာကိုကောက်ကျစ်စဉ်းလဲသူ 'တရားသူကြီး' သည် ဝှေးစေ့ဝန်ရှိသူ 'ဝှေးစေ့ကြီးသူ' ဖြစ်ရ လေပြီ။ သူ့ သား မယားကို သွားလာသော ထိုသူသည် မစင်တွင်း၌ နစ်မြုပ်ရလေပြီ၊ ပုဏ္ဏားပျက်သည် မစင်ကိုစားရလေပြီ။")
L.append("လင်ကို ကျူးလွန်၍ ကျင့်သော မိန်းမသည် အရေမရှိသော ပြိတ္တာမ ဖြစ်ရလေပြီ၊ နတ်ဝင်မ 'နတ်ကတော်' သည် အရုပ်ဆိုးမ ဖြစ်ရလေပြီ၊ လင်တူမယားကို မီးအိုး ကင်းဖြင့်လောင်းသောမိန်းမသည် မီးကျီး ပြိတ္တာမ ဖြစ်ရလေပြီ။")
L.append("ခိုးသူသတ်ယောက်ျားသည် ဦးခေါင်းပြတ် ပြိတ္တာဖြစ်ရပြီ၊ ကဿပမြတ်စွာဘုရား သာသနာတော်၌ရှင်ရဟန်းဖြစ်ကြသော ရဟန်း ရဟန်းမိန်းမ သိက္ခမာန် သာမဏေ သာမဏေမတို့သည် ထိုအခါ၌မကောင်းမှုကို ပြုကုန်ပြီ၊ တိုသူတို့သည် ကောင်းကင်ပျံ မီးလောင်ပြိတ ္တာများ ဖြစ်ကြရပြီ။")
L.append("တပေါဒါမြစ် ရာဇဂြိုဟ်စစ်ပွဲ ဆင်ပြောင်တို့ ဆင်းသက်ခြင်း အသျှင်သောဘိတ ရဟန္တာ ရဟန်းသည် မဟာကပ်ငါးရာကို အောက်မေ့နိုင်၏၊ ဤကား ခေါင်းစဉ် မာတိကာတည်း။")
L.append("ဝီနီတဝတ္ထု ဖြတ်ထုံးများ")

orig = "\n".join(L)

def cut_after(marker):
    i = orig.find(marker)
    assert i >= 0, "not found: " + marker
    return i + len(marker)

def cut_before(marker):
    i = orig.find(marker)
    assert i >= 0, "not found: " + marker
    return i

cuts = []
# after entry 1 (include the line-ending newline)
c = cut_after("မသင့်၊")
assert orig[c] == "\n"
cuts.append(c + 1)
# before entry 3
cuts.append(cut_before("သံယောဇဉ်"))
# after entry 3 (include newline)
c = cut_after("လုပ်ကျွေးခြင်း။")
assert orig[c] == "\n"
cuts.append(c + 1)
# before entry 5: first "ထို့ပြင်" on line 4
i = orig.find("လုံ့လဝီရိယ ထို့ပြင်")
assert i >= 0
cuts.append(i + len("လုံ့လဝီရိယ "))
# after entry 5
cuts.append(cut_after("ကြောက်သည်၊"))
# before entry 7: second "ထို့ပြင်" on line 4
i = orig.find("နှစ်သိမ့်ခြင်း ထို့ပြင်")
assert i >= 0
cuts.append(i + len("နှစ်သိမ့်ခြင်း "))
# after entry 7 (include newline)
c = cut_after("သည်းခံခြင်းနှစ်မျိုး။")
assert orig[c] == "\n"
cuts.append(c + 1)
# before entry 9
cuts.append(cut_before("အိမ်ရာတည်ထောင်"))
# after entry 9 (include newline)
c = cut_after("ဖဲသွားပြီ။")
assert orig[c] == "\n"
cuts.append(c + 1)
# before entry 11
cuts.append(cut_before("အသားတုံး"))
# before entry 12
cuts.append(cut_before("သန်လျက်"))
# before entry 13
cuts.append(cut_before("မြှား"))
# after entry 13 (include newline)
c = cut_after("ရထားထိန်း။")
assert orig[c] == "\n"
cuts.append(c + 1)
# after entry 14
cuts.append(cut_after("မည်၏၊"))
# after entry 15
cuts.append(cut_after("ဖြစ်ရ လေပြီ။"))
# after entry 16
cuts.append(cut_after("နစ်မြုပ်ရလေပြီ၊"))
# after entry 17 (include newline)
c = cut_after("မစင်ကိုစားရလေပြီ။")
assert orig[c] == "\n"
cuts.append(c + 1)
# after entry 18
cuts.append(cut_after("ပြိတ္တာမ ဖြစ်ရလေပြီ၊"))
# after entry 19
cuts.append(cut_after("အရုပ်ဆိုးမ ဖြစ်ရလေပြီ၊"))
# after entry 20 (include newline)
c = cut_after("ဖြစ်ရလေပြီ။")
assert orig[c] == "\n"
cuts.append(c + 1)
# after entry 21
cuts.append(cut_after("ပြိတ္တာဖြစ်ရပြီ၊"))
# after entry 22
cuts.append(cut_after("ရှင်ရဟန်းဖြစ်ကြသော"))
# after entry 23
cuts.append(cut_after("သိက္ခမာန်"))
# after entry 24
cuts.append(cut_after("သာမဏေမ"))
# after entry 25 (include newline)
c = cut_after("ဖြစ်ကြရပြီ။")
assert orig[c] == "\n"
cuts.append(c + 1)
# after entry 26
cuts.append(cut_after("ဆင်းသက်ခြင်း"))

assert len(cuts) == 26, len(cuts)
for a, b in zip(cuts, cuts[1:]):
    assert a < b, (a, b)

starts = [0] + cuts
ends = cuts + [len(orig)]
entries = [orig[s:e] for s, e in zip(starts, ends)]
assert len(entries) == 27, len(entries)
assert "".join(entries) == orig
for e in entries:
    assert e.strip() != ""

align = [{"n": 1, "text": e} for e in entries]
out = json.dumps({"align": align}, ensure_ascii=False)

with open("align.json", "w", encoding="utf-8") as f:
    f.write(out)

for idx, e in enumerate(entries, 1):
    print("=== entry %d ===" % idx)
    print(e)
print("SUM n =", sum(a["n"] for a in align))
print("concat OK:", "".join(entries) == orig)
