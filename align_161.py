# -*- coding: utf-8 -*-
import json

with open("orig_161.txt", "r", encoding="utf-8") as f:
    orig = f.read()

# Cut markers: exact substrings at which each segment ends (in order).
cuts = [
    "အသျှင် ဒဠှိကအား-\n",        # seg1 end (line1 + newline)
    "လျှောက်၏။\n",                # seg2 end (line2 + newline)
    "မေးရာ ",                       # seg3 end (+ trailing space)
    "လျှောက်ထားသဖြင့် ",           # seg4 end (+ trailing space)
    "ဖြတ်စေသော် ",                 # seg5 end (+ trailing space)
    "ငါးပဲမတန်ရကား ",              # seg6 end (+ trailing space)
    "(ဆုံးဖြတ်ပြီးနောက်) ",         # seg7 end (+ trailing space)
    "ဟောကြား၏၊ ",                  # seg8 end (+ trailing space)
    "(၁၅၀)\n",                     # seg9 end (line3 + newline)
    # seg10 = rest of the string
]

segments = []
pos = 0
for cut in cuts:
    idx = orig.index(cut, pos)
    end = idx + len(cut)
    segments.append(orig[pos:end])
    pos = end

segments.append(orig[pos:])  # seg10: remainder

assert len(segments) == 10
for s in segments:
    assert len(s) > 0, "empty segment"

joined = "".join(segments)
print("MATCH:", joined == orig)
if joined != orig:
    for i, (a, b) in enumerate(zip(joined, orig)):
        if a != b:
            print("first diff at", i, repr(a), repr(b))
            break

out = {"align": [{"n": 1, "text": s} for s in segments]}
print(json.dumps(out, ensure_ascii=False))
