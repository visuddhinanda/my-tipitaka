# -*- coding: utf-8 -*-
import json, sys

with open("_orig_153.txt", encoding="utf-8") as f:
    orig = f.read().rstrip("\n")

# Rule 5: newlines between Burmese blocks may be treated as spaces
normalized = orig.replace("\n", " ")

# Each anchor is the exact text that ends the corresponding entry (found
# sequentially, i.e. the NEXT occurrence after the previous cut).
anchors = [
    "သနားသဖြင့် လွှတ်လိုက်၏၊ ",                        # 1  -> S1
    "(မေးတော်မူရာ) ",                                    # 2  -> S2
    "(လျှောက်ထား၏)။ ",                                  # 3  -> S3
    "(၉၂) ",                                              # 4  -> S4
    "မိနေသော ဝက်ကို ",                                   # 5  -> S5
    "လွှတ်လိုက်၏၊ ",                                      # 6  -> S6
    "(၉၃) ",                                              # 7  -> S7
    "လွှတ် လိုက်၏။ပ။ ကျော့ကွင်း၌ မိနေသော သမင်ကို ",  # 8  -> S8
    "လွှတ်လိုက်၏။ပ။ မြှုံး၌ မိနေကြသော ငါးတို့ကို ",    # 9  -> S9
    "ဖြစ်၍လွှတ်လိုက်၏၊ ",                               # 10 -> S10
    "(၉၄-၉၇) ",                                          # 11 -> S11
    "ဥစ္စာကိုမြင်၍ ",                                    # 12 -> S12
    "လှိမ့်ပြီး ယူ၏၊ ",                                 # 13 -> S13
    "(၉၈) ",                                              # 14 -> S14
    "သားတစ်ကို ",                                         # 15 -> S15
    "ကောက်ယူ၏၊ ",                                        # 16 -> S16
    "စွပ်စွဲကြကုန်၏၊ ",                                  # 17 -> S17+S18
    "(၉၉) ",                                              # 18 -> S19
    "သားတစ်ကို ",                                         # 19 -> S20
    "ကောက်ယူ၏၊ ",                                        # 20 -> S21
    "စွပ်စွဲကြကုန်၏၊ ",                                  # 21 -> S22+S23
    "(၁၀၀)",                                              # 22 -> S24
]

ns = [1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,2,1,1,1,2,1]

assert len(anchors) == 22 == len(ns)

entries = []
pos = 0
for i, a in enumerate(anchors):
    idx = normalized.find(a, pos)
    if idx == -1:
        print("ANCHOR NOT FOUND:", i, repr(a), "at pos", pos)
        print("context:", repr(normalized[pos:pos+120]))
        sys.exit(1)
    end = idx + len(a)
    entries.append(normalized[pos:end])
    pos = end

ok = True
if pos != len(normalized):
    print("LEFTOVER:", repr(normalized[pos:pos+80])); ok = False
if "".join(entries) != normalized:
    print("CONCATENATION MISMATCH"); ok = False
if sum(ns) != 24:
    print("N SUM != 24:", sum(ns)); ok = False
if any(e.strip() == "" for e in entries):
    print("EMPTY ENTRY"); ok = False
if not ok:
    sys.exit(1)

print("ALL CHECKS PASSED  |  entries:", len(entries), "| n sum:", sum(ns))
for i, e in enumerate(entries):
    print(f"[{i+1:02d}] n={ns[i]} | {e}")

out = {"align": [{"n": ns[i], "text": entries[i]} for i in range(len(entries))]}
with open("_align_153.json", "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
print()
print(json.dumps(out, ensure_ascii=False, separators=(",", ":")))
