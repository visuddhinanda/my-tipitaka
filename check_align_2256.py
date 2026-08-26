# -*- coding: utf-8 -*-
import json

para1 = "၅၈၅။ ''အသျှင်ဘုရားတို့ သံဃာသည် အကျွန်ုပ်၏ (စကားကို) နာတော်မူလော့၊ သံဃာ အားလျောက်ပတ်သော အခါရှိသော ကံသည် ဖြစ်ငြားအံ့၊ သံဃာသည် ဤမည်သော ရဟန်းကို ရွှေငွေစွန့်ရဟန်းဟု သမုတ်ရာ၏၊ ဤကား သိစေခြင်းတည်း။"
para2 = "အသျှင်ဘုရားတို့ သံဃာသည် အကျွန်ုပ်၏ (စကားကို) နာတော်မူလော့၊ သံဃာသည် ဤ မည်သောရဟန်းကို ရွှေငွေစွန့်ရဟန်းဟု သမုတ်၏၊ အကြင်အသျှင်အား ဤမည်သော ရဟန်းကို ရွှေငွေစွန့်ရဟန်းဟုသမုတ်ခြင်းကို နှစ်သက်၏၊ ထိုအသျှင်သည် ဆိတ်ဆိတ် နေရာ၏၊ အကြင် အသျှင်အား နှစ်သက်ခြင်းမရှိ၊ ထိုအသျှင်သည် ပြောဆိုရာ၏။"
para3 = "သံဃာသည် ဤမည်သော ရဟန်းကို ရွှေငွေစွန့်ရဟန်းဟု သမုတ်အပ်ပြီ၊ သံဃာအား နှစ်သက်ခြင်းရှိ၏၊ ထို့ကြောင့် ဆိတ်ဆိတ် နေ၏၊ ဤသို့ ဆိတ်ဆိတ်နေသဖြင့် ဤနှစ်သက်သည့် အဖြစ်ကို သိမှတ်ရပါသည်ဟု (သိစေရမည်)။"
para4 = "သမ္မုတိရပြီးသော ထိုရဟန်းသည် အမှတ်နိမိတ်ကို မပြုဘဲ ကျစေရမည် 'စွန့်ပစ်ရမည်'၊ အကယ်၍အမှတ်နိမိတ်ကို ပြု၍ ကျစေအံ့ 'စွန့်ပစ်အံ့'၊ ဒုက္ကဋ်အာပတ် သင့်၏။"

original = "\n".join([para1, para2, para3, para4])
normalized = original.replace("\n", " ")

def cut(s, markers):
    parts = []
    start = 0
    for m in markers:
        idx = s.index(m, start)
        parts.append(s[start:idx + len(m)])
        start = idx + len(m)
    parts.append(s[start:])
    return parts

p1 = cut(para1, ["နာတော်မူလော့၊", "သမုတ်ရာ၏၊"])      # Pali 1,2,3
p2 = cut(para2, ["နာတော်မူလော့၊", "သမုတ်၏၊", "နေရာ၏၊"])  # Pali 4,5,6,7
p3 = cut(para3, ["သမုတ်အပ်ပြီ၊"])                        # Pali 8,9
p4 = cut(para4, ["'စွန့်ပစ်ရမည်'၊"])                       # Pali 10,11

assert [len(x) for x in (p1, p2, p3, p4)] == [3, 4, 2, 2]

# treat newline between blocks as a space: add leading space to first entry of each new paragraph
segments = p1 + p2 + p3 + p4
for i in [3, 7, 9]:
    segments[i] = " " + segments[i]

joined = "".join(segments)
assert joined == normalized, "CONCAT MISMATCH:\n%r\nvs\n%r" % (joined, normalized)
for i, s in enumerate(segments):
    assert s in normalized, "segment %d not a substring" % i
    assert s.strip(), "segment %d empty" % i

align = [{"n": 1, "text": s} for s in segments]
total = sum(a["n"] for a in align)
assert total == 11, total
print(json.dumps({"align": align}, ensure_ascii=False))
print("OK total n =", total, "segments =", len(segments), file=__import__("sys").stderr)
