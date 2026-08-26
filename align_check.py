# -*- coding: utf-8 -*-
import json

with open("original.txt", encoding="utf-8") as f:
    orig = f.read().rstrip("\n")

# treat line breaks between blocks as single spaces
norm = orig.replace("\n", " ")

# end-of-segment markers, in order (each must be unique in norm)
markers = [
    "ရဟန်းကိုဖုံးလွှမ်းလို၍။",
    "မဆက်စပ်သော။",
    "ယောက်ျားတစ်ဦး တစ်ယောက်တည်း။",
    "မိန်းမတစ်ဦး တစ်ယောက်တည်း။",
    "ရက်ကန်းအလုပ်သမားတို့ကို။",
    "သင်္ကန်းတစ်မျိုးမျိုးတည်း။",
    "ရက်စေ၏။",
    "ထိုရဟန်းသည် ။",
    "မလျှောက်အပ်ဘဲ။",
    "တစ်စုံတစ်ခုသော အရပ်သို့ ချဉ်းကပ်၍။",
    "ရောက်ငြားအံ့ဟူသည်",
    "ဟု စီရင်ငြားအံ့။",
    "ပေးကမ်းငြားအံ့ဟူရာ၌",
    "တရားကိုသော်လည်း ဟောအံ့၊",
    "ဒုက္ကဋ်အာပတ်သင့်၏။",
    "ရှိ၏၊",
    "ပုဂ္ဂိုလ်အားသော် လည်းကောင်း စွန့်ရမည်။",
    "ရှိပါသည်၊",
]

ns = [1,1,1,1,1,1,1,1,2,1,1,3,1,1,1,1,1,1,1]

assert len(ns) == len(markers) + 1

segs = []
pos = 0
for m in markers:
    i = norm.find(m, pos)
    assert i != -1, "marker not found: " + m
    assert norm.find(m, i + len(m)) == -1, "marker not unique: " + m
    end = i + len(m)
    if end < len(norm) and norm[end] == " ":
        end += 1  # absorb the space that replaced a line break
    segs.append(norm[pos:end])
    pos = end

assert pos < len(norm), "no leftover text for final segment"
segs.append(norm[pos:])  # final segment (Pali 22)

joined = "".join(segs)
assert pos + len(norm[pos:]) == len(norm)
print("num segments:", len(segs))
print("sum n:", sum(ns), " (must be 22)")
print("concat == normalized original:", joined == norm)
if joined != norm:
    for k, (a, b) in enumerate(zip(joined, norm)):
        if a != b:
            print("first mismatch at index", k, repr(a), repr(b))
            break
    print("lengths:", len(joined), len(norm))
    raise SystemExit(1)

out = {"align": [{"n": n, "text": t} for n, t in zip(ns, segs)]}
with open("out.json", "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=1)
print(json.dumps(out, ensure_ascii=False))
