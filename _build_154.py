# -*- coding: utf-8 -*-
"""Build alignment for cs_para 154 (paras 344-348, section 154)."""
import json, re, sys

# 1) authoritative task data
task = None
with open("data/tasks/01_vinaya_01.jsonl", encoding="utf-8") as f:
    for line in f:
        t = json.loads(line)
        if t.get("cs_para") == 154:
            task = t; break
assert task, "task 154 not found"
mm = task["mm"].rstrip("\n")
pali = task["pali"]
n_sent = task["n_sent"]

# 2) normalize: newlines between blocks -> space (allowed by rule 5)
normalized = mm.replace("\n", " ")

# 3) anchors: exact text ending each entry, found sequentially (next occurrence)
anchors = [
    "မျှောကုန်၏၊ ",                                   # 1  S1   [344]
    "မျောကုန်ရာ ",                                     # 2  S2
    "ဆယ်ယူထားကုန်၏၊ ",                               # 3  S3
    "စွပ်စွဲကြကုန်၏၊ ",                               # 4  S4+S5  (codesuṃ+quote)
    "(၁၀၁) ",                                         # 5  S6    end [344]
    "မျှောကုန်၏၊ ",                                   # 6  S7    [345]
    "မျောကုန်ရာ ",                                     # 7  S8
    "ရဟန်းတို့သည် ",                                  # 8  S9  (Bhikkhū –)
    "ဆယ်ယူထားကြကုန်၏၊ ",                           # 9  S10
    "စွပ်စွဲကြကုန်၏၊ ",                               # 10 S11+S12
    "(၁၀၂) ",                                         # 11 S13   end [345]
    "ကျင်ကြီးစွန့်ရန်သွား၏၊ ",                       # 12 S14   [346]
    "ကောက်ယူလေရာ ",                                  # 13 S15
    "စွပ်စွဲ၏၊ ",                                      # 14 S16+S17
    "(၁၀၃) ",                                         # 15 S18   end [346]
    "ကပ်ငြိ၏၊ ",                                      # 16 S19   [347]
    "ထိုရဟန်းသည် ",                                  # 17 S20 (So bhikkhu –)
    "ယူ၏၊ ",                                          # 18 S21
    "စွပ်စွဲကြကုန်၏၊ ",                               # 19 S22+S23
    "(၁၀၄) ",                                         # 20 S24   end [347]
    "ကပ်ငြိ၏၊ ",                                      # 21 S25   [348]
    "ထိုရဟန်းသည် ",                                  # 22 S26 (So bhikkhu –)
    "ယူ၏၊ ",                                          # 23 S27
    "ဟုစွပ်စွဲကြကုန်၏၊ ",                            # 24 S28+S29
    # 25 S30 = remainder to end [348]
]
ns = [1,1,1,2,1, 1,1,1,1,2,1, 1,1,2,1, 1,1,1,2,1, 1,1,1,2]
assert len(anchors) == 24 and len(ns) == 24

entries = []
pos = 0
for i, a in enumerate(anchors):
    idx = normalized.find(a, pos)
    if idx == -1:
        print("ANCHOR NOT FOUND:", i, repr(a), "at pos", pos)
        print("context:", repr(normalized[pos:pos+120])); sys.exit(1)
    end = idx + len(a)
    entries.append(normalized[pos:end])
    pos = end
# last entry: remainder
entries.append(normalized[pos:])
ns.append(1)
assert len(entries) == 25

# 4) mechanical checks (mirror tools/check_align.py)
flat = lambda s: re.sub(r"\s+", "", s)
assert "".join(entries) == normalized, "CONCAT != normalized"
assert flat("".join(entries)) == flat(mm), "FLAT MISMATCH"
assert sum(ns) == n_sent, f"sum(n) {sum(ns)} != {n_sent}"
assert all(e.strip() for e in entries), "EMPTY ENTRY"
k = 0
for g, n in zip(entries, ns):
    seg = pali[k:k+n]; k += n
    assert len({s['para'] for s in seg}) == 1, f"cross-para: {seg}"
print("ALL CHECKS PASSED | entries:", len(entries), "| sum(n):", sum(ns),
      "| flat chars:", len(flat(mm)))

out = {"align": [{"n": ns[i], "text": entries[i]} for i in range(len(entries))]}
with open("_align_154.json", "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
print(json.dumps(out, ensure_ascii=False, separators=(",", ":")))
