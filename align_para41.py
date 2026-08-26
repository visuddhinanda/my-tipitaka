# -*- coding: utf-8 -*-
# Build + verify sentence alignment for cs_para 41 (monkey story, Vinaya).
# Source of exact Burmese text: md/01_vinaya_01.md section "@@ 41".
import json, re, sys

MD = "/mnt/visuddhinanda/workspace/my-tipitaka/md/01_vinaya_01.md"
lines = open(MD, encoding="utf-8").read().split("\n")

# Extract the 5 Burmese lines of para 41 (right after "@@ 41", before "@@ 42" / page marker)
start = None
for i, ln in enumerate(lines):
    if ln.strip() == "@@ 41":
        start = i + 1
        break
assert start is not None, "@@ 41 marker not found"
para_lines = []
for ln in lines[start:]:
    s = ln.strip()
    if s.startswith("@@") or s.startswith("<!--"):
        break
    if s:
        para_lines.append(s)
assert len(para_lines) == 5, "expected 5 Burmese lines, got %d" % len(para_lines)

# 缅译原文: line breaks between blocks are treated as spaces
orig = " ".join(para_lines)

# ---------------------------------------------------------------
# Segmentation: contiguous slices, concatenation must equal orig.
# n = number of Pali sentences covered by the slice (16 in total).
# Pali 5 (speech framing) wraps the quote of Pali 6-7 in Burmese,
# so 5-7 are grouped as one unit.
# ---------------------------------------------------------------
segments = [
    # Pali 1-4 (paragraph-opening line, 1:1)
    (1, "၄၁။ ထိုအခါ ထိုမျောက်မသည် (ကျောင်းနေ) ရဟန်းထံသို့ ချဉ်းကပ်လာ၏၊"),
    (1, " ထိုအခါ ထိုရဟန်းသည် ဆွမ်းအချို့ကို စား၍ အချို့ကို မျောက်မအား ပေး၏၊"),
    (1, " ထိုနောက် ထိုမျောက်မသည် ဆွမ်းကို စားပြီး၍ ထိုရဟန်းအား ခါးကို ကွပေး၏၊"),
    (1, " ထိုအခါ ထိုရဟန်းသည် ထိုမျောက်မ၌ မေထုန်အကျင့်ကို (ပြုကျင့်) မှီဝဲ၏။"),
    # Pali 5-7: framing + first utterance (word order interleaved -> one group)
    (3, " ထိုအခါ ထို (အာဂန္တု) ရဟန်းတို့သည် ထို (ကျောင်းနေ) ရဟန်းကို ''ငါ့သျှင် မြတ်စွာဘုရားသည် သိက္ခာပုဒ်တော်ကို ပညတ်တော်မူအပ်ပြီး မဟုတ်ပါလော၊ ငါ့သျှင် သင်သည် အဘယ်ကြောင့် မျောက်မ၌ မေထုန်အကျင့်ကို (ပြုကျင့်) မှီဝဲဘိသနည်း''ဟု ပြောဆိုကြကုန်၏။"),
    # Pali 8-9 (1:1)
    (1, " ငါ့သျှင်တို့ မြတ်စွာဘုရားသည် သိက္ခာပုဒ်တော်ကို ပညတ်တော်မူအပ်သည်ကား မှန်ပါ၏၊"),
    (1, " သို့ရာတွင် ထိုသိက္ခာပုဒ်ကို လူမိန်းမ၌သာ ပညတ်တော်မူအပ်ပါသည်၊ တိရစ္ဆာန်မ၌ ပညတ်တော်မူအပ်သည် မဟုတ်ပါဟု (ပြန်၍ လျှောက်၏)၊"),
    # Pali 10-15 (1:1)
    (1, " ငါ့သျှင် ထို (တိရစ္ဆာန်မ၌ မေထုန်အကျင့်ကို ပြုကျင့်မှီဝဲခြင်း) သည် လူမိန်းမ၌ (ပြုကျင့်) မှီဝဲခြင်းနှင့် အတူတူပင် မဟုတ်ပါလော၊"),
    (1, " ငါ့သျှင် (သင်၏ အမှုသည်) ရဟန်းတို့အား မလျောက်ပတ်၊ မလျော်ကန်၊ မသင့်တင့်၊ ရဟန်းတို့အပြုအမူ မဟုတ်၊ မအပ်၊ မပြုသင့်။"),
    (1, " ငါ့သျှင် အဘယ်ကြောင့် သင်သည် ဤသို့ကောင်းစွာ ဟောတော်မူအပ်သော သာသနာတော် 'ဓမ္မဝိနယ' ၌ ရဟန်းပြုပြီး၍ မြတ်သော အကျင့်ကိုအသက်ထက်ဆုံး ပြည့်စုံ စင်ကြယ်စွာ ကျင့်ရန် မတတ်နိုင်ဘိသနည်း၊"),
    (1, " ငါ့သျှင် မြတ်စွာဘုရားသည် များစွာသော အကြောင်းဖြင့် ရာဂနှင့်တကွ ဖြစ်ခြင်းငှါ တရားတော်ကို ဟောတော်မမူဘဲ ရာဂကင်းရန် ဟောတော်မူသည် မဟုတ်ပါလော။ပ။ ကာမဂုဏ် အပူအအိုက်တို့၏ ငြိမ်းအေးမှုကို ဟောတော်မူသည်မဟုတ်ပါလော၊"),
    (1, " ငါ့သျှင် ဤ (သင်ပြုမိသော ယုတ်မာမှု) သည် မကြည်ညိုသေးသော သူတို့ိုအားကြည်ညိုစေခြင်းငှါ လည်းကောင်း၊ ကြည်ညိုပြီးသော သူတို့ိုအား တိုး၍ကြည်ညိုစေခြင်းငှါလည်းကောင်း မဖြစ်နိုင်ပေ၊"),
    (1, " ငါသျှင် အမှန်စင်စစ် ဤ (သင်ပြုမိသော ယုတ်မာမှု) သည်မကြည်ညိုသေးသော သူတို့အား မကြည်ညိုစေခြင်းငှါ လည်းကောင်း၊ ကြည်ညိုပြီးသောအချို့သူတို့အား အကြည်ညိုပျက်စေခြင်းငှါလည်းကောင်း ဖြစ်ပေ၏ဟု (ပြောဆိုကြကုန်၏)။"),
    # Pali 16 (1:1)
    (1, " ထို့နောက် ထိုရဟန်းတို့သည် ထို (မျောက်မ၌ မေထုန်အကျင့်ကို ပြုကျင့်သော) ရဟန်းကို များစွာသော အကြောင်းဖြင့် ကဲ့ရဲ့ပြစ်တင်ကြပြီးလျှင် မြတ်စွာဘုရားအား ဤအကြောင်းကို လျှောက်ထားကြကုန်၏။"),
]

# ---------------------------------------------------------------
# Verification
# ---------------------------------------------------------------
# 1) every segment must be non-empty
assert all(t for _, t in segments), "empty segment found"
# 2) segments must occur contiguously, in order, covering the whole text
pos = 0
for n, t in segments:
    idx = orig.find(t, pos)
    assert idx == pos, "segment not contiguous at pos %d (found %d): %r" % (pos, idx, t[:30])
    pos += len(t)
assert pos == len(orig), "segments do not cover the whole text: %d != %d" % (pos, len(orig))
# 3) sum of n == number of Pali sentences (16)
total_n = sum(n for n, _ in segments)
assert total_n == 16, "sum of n = %d, expected 16" % total_n
# 4) no segment crosses a paragraph boundary (all within cs_para 41 -> trivially true)

result = {"align": [{"n": n, "text": t} for n, t in segments]}
print(json.dumps(result, ensure_ascii=False))
