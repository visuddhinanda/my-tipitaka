# -*- coding: utf-8 -*-
import json

orig = """၅၇၈။ အကြင်ဟူသည် အကြင်သို့သဘောရှိသော။ပ။
ရဟန်းဟူသည်။ပ။ ဤအရာ၌ ဤဉတ္တိစတုတ္ထကံဖြင့် ရဟန်းအဖြစ်သို့ ရောက်သူကို ''ရဟန်း''ဟုအလိုရှိအပ်၏။
ဆွေမျိုးမတော်စပ်သောဟူသည် အမိဘက်မှသော်လည်းကောင်း၊ အဖဘက်မှသော်လည်းကောင်းခုနစ်ဆက်မြောက်ဘိုးဘေးအစုံတိုင်အောင် မဆက်စပ်သော။
ဘိက္ခုနီမ မည်သည် နှစ်ဖက်သော သံဃာ၌ ပဉ္စင်းဖြစ်သော (ဘိက္ခုနီမတည်း)။
ဖွပ်လော့ဟုစေခိုင်းအံ့၊ ဒုက္ကဋ်အာပတ်သင့်၏။ ဖွပ်အပ်ပြီး သိုးမွေးတို့သည် စွန့်ခြင်း (ဝိနည်းကံ) ရှိကုန်၏။ ဆိုးလော့ဟုစေခိုင်းအံ့၊ ဒုက္ကဋ်အာပတ် သင့်၏။ ဆိုးအပ်ပြီး သိုးမွေးတို့သည် စွန့်ခြင်း (ဝိနည်းကံ) ရှိကုန်၏။ ဖြေရှင်းလော့ဟုစေခိုင်းအံ့၊ ဒုက္ကဋ်အာပတ် သင့်၏။ ဖြေရှင်းအပ်ပြီး သိုးမွေးတို့သည် စွန့်ခြင်း (ဝိနည်းကံ) ရှိကုန်၏။ သံဃာအားသော်လည်းကောင်း၊ ဂိုဏ်းအားသော်လည်ကောင်း၊ ပုဂ္ဂိုလ်အားသော်လည်းကောင်း စွန့်ရမည်။
ရဟန်းတို့ ဤသို့ စွန့်ရမည်။ပ။
''အသျှင်ဘုရားတို့ ဤအကျွန်ုပ်၏ သိုးမွေးတို့သည် ဆွေမျိုးမတော်စပ်သော ဘိက္ခုနီမကိုဖွပ်စေအပ်သဖြင့် စွန့်ထိုက်ပါကုန်၏၊ အကျွန်ုပ်သည် ဤသိုးမွေးတို့ကို သံဃာအား စွန့်ပါ၏''ဟု။ပ။ ပေးရာ၏ဟု။ပ။ ပေးကုန်ရာ၏ဟု။ပ။ အသျှင်အား ပေးပါ၏ဟု (ပြန်ပေးရမည်)။"""

# end-of-segment markers, in order of appearance; each segment ends right after its marker
ends = [
    "အလိုရှိအပ်၏။",                                             # 1  (sentence 1)
    "မဆက်စပ်သော။",                                                # 2  (sentence 2)
    "(ဘိက္ခုနီမတည်း)။",                                           # 3  (sentence 3)
    "ဒုက္ကဋ်အာပတ်သင့်၏။",                                          # 4  (sentence 4)
    "ဖွပ်အပ်ပြီး သိုးမွေးတို့သည် စွန့်ခြင်း (ဝိနည်းကံ) ရှိကုန်၏။",  # 5  (sentence 5)
    "ဆိုးလော့ဟုစေခိုင်းအံ့၊ ဒုက္ကဋ်အာပတ် သင့်၏။",                  # 6  (sentence 6)
    "ဆိုးအပ်ပြီး သိုးမွေးတို့သည် စွန့်ခြင်း (ဝိနည်းကံ) ရှိကုန်၏။",  # 7  (sentence 7)
    "ဖြေရှင်းလော့ဟုစေခိုင်းအံ့၊ ဒုက္ကဋ်အာပတ် သင့်၏။",              # 8  (sentence 8)
    "ဖြေရှင်းအပ်ပြီး သိုးမွေးတို့သည် စွန့်ခြင်း (ဝိနည်းကံ) ရှိကုန်၏။",  # 9  (sentence 9)
    "ပုဂ္ဂိုလ်အားသော်လည်းကောင်း စွန့်ရမည်။",                        # 10 (sentence 10)
    "စွန့်ထိုက်ပါကုန်၏၊",                                          # 11 (sentence 11)
]
ns = [1] * 12  # all twelve entries cover exactly one Pali sentence

# locate cut points
pos = 0
cuts = []
for m in ends:
    i = orig.find(m, pos)
    assert i != -1, "marker not found: %r" % m
    cuts.append(i + len(m))
    pos = i + len(m)
cuts.append(len(orig))

# build segments by slicing the original (verbatim, byte-exact)
segs = []
prev = 0
for c in cuts:
    segs.append(orig[prev:c])
    prev = c

# --- verification ---
assert len(segs) == 12, "expected 12 segments, got %d" % len(segs)
assert sum(ns) == 12, "sum of n must equal number of Pali sentences"
assert "".join(segs) == orig, "CONCATENATION MISMATCH"
for s in segs:
    assert s.strip() != "", "empty segment"

norm = orig.replace("\n", " ")
assert "".join(s.replace("\n", " ") for s in segs) == norm, "NORMALIZED MISMATCH"
assert "  " not in orig, "double space found"
assert not any(line != line.rstrip() for line in orig.split("\n")), "trailing space found"

print("orig len (raw, incl newlines):", len(orig))
print("orig len (newline->space)    :", len(norm))
print("segments:", len(segs))
print("sum(n):", sum(ns))

align = [{"n": n, "text": t} for n, t in zip(ns, segs)]
out = json.dumps({"align": align}, ensure_ascii=False)
print("---JSON---")
print(out)
