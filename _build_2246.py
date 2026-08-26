# -*- coding: utf-8 -*-
"""Build alignment for cs_para 2246-2248 (Upananda / rūpiya story).

Fragments are derived by SLICING the exact original text at boundary anchors,
so fragment texts are guaranteed substrings of the original. We only type the
short anchors; any anchor typo fails loudly.
"""
import json, sys, re

ORIG_PATH = "/mnt/visuddhinanda/workspace/my-tipitaka/_orig_2246.txt"
with open(ORIG_PATH, encoding="utf-8") as f:
    orig = f.read()
if orig.endswith("\n"):
    orig = orig[:-1]

# (n, anchor) — anchor is the exact start text of the fragment (a prefix of it).
# Paragraph-break whitespace belongs to the END of the preceding fragment,
# because anchors do not include leading whitespace.
segs = [
    (1, "၅၈၂။"),                                                     # Pali 1
    (1, "သာကီဝင်မင်းသား အသျှင်ဥပနန္ဒသည်"),                          # Pali 2
    (1, "ထိုအမျိုး၌ အကြင်"),                                        # Pali 3
    (1, "ထိုအခါ ညချမ်း"),                                            # Pali 4
    (1, "ထိုစမဲဟင်းလျာမှ"),                                          # Pali 5
    (2, "ထိုအမျိုး၏ ကလေး"),                                         # Pali 6-7
    (3, "ထိုအခါ ထိုယောက်ျားသည် ဇနီးကို"),                          # Pali 8-10
    (1, "ထိုအခါ သာကီဝင်"),                                          # Pali 11
    (1, "ခင်းထားသော နေရာ၌ ထိုင်၏၊"),                               # Pali 12
    (1, "ထိုအခါ ထိုယောက်ျားသည်သာကီဝင်"),                           # Pali 13
    (1, "ရှိခိုးပြီးလျှင်"),                                          # Pali 14
    (7, "သာကီဝင်မင်းသား အသျှင်ဥပနန္ဒကို"),                          # Pali 15-21
    (1, "ဒါယကာ အသပြာကို ငါ့အား"),                                 # Pali 22
    (1, "မှန်ပါသည် အသျှင်ဘုရား စွန့်လှူပြီးပါပြီ"),                 # Pali 23
    (1, "ဒါယကာ ငါ့အား ထိုအသပြာကိုပင်"),                           # Pali 24
    (2, "ထိုအခါ ထိုယောက်ျားသည် သာကီဝင်"),                         # Pali 25-26
    (1, "ရဟန်းတို့သည်ကဲ့ရဲ့"),                                      # Pali 27
    (2, "အလိုနည်းသော ရဟန်းတို့သည်"),                               # Pali 28-29
    (1, "ထိုအခါ ထိုရဟန်းတို့သည်"),                                  # Pali 30
    (1, "မှန်ပါသည် မြတ်စွာဘုရားဟု"),                               # Pali 31
    (1, "ဘုန်းတော်ကြီးသော မြတ်စွာဘုရားသည် ကဲ့ရဲ့တော်မူ၏"),        # Pali 32
    (1, "(မဂ်ဖိုလ်မှ) အချည်းနှီးဖြစ်သောယောက်ျား ဤ (သင်ပြုမိသောအမှု)"),  # Pali 33
]

# --- derive fragments by slicing ---
anchors = [a for _, a in segs]
cuts = []
pos = 0
for i, a in enumerate(anchors):
    idx = orig.find(a, pos)
    assert idx != -1, f"anchor #{i} not found at/after {pos}: {a!r}"
    cuts.append(idx)
    pos = idx + len(a)
cuts.append(len(orig))

frags = []
for i in range(len(anchors)):
    t = orig[cuts[i]:cuts[i + 1]]
    assert t, f"empty fragment #{i}"
    assert t.startswith(anchors[i]), f"fragment #{i} does not start with its anchor"
    frags.append(t)

# --- exact concat check (byte-for-byte) ---
joined = "".join(frags)
if joined != orig:
    print("EXACT CONCAT MISMATCH")
    n = min(len(joined), len(orig))
    for i in range(n):
        if joined[i] != orig[i]:
            print("first diff at", i)
            print("joined:", repr(joined[max(0, i - 20):i + 20]))
            print("orig  :", repr(orig[max(0, i - 20):i + 20]))
            break
    print("len joined:", len(joined), "len orig:", len(orig))
    sys.exit(1)
print("exact concat match: OK")

# --- whitespace-stripped check (check_align.py semantics) ---
flat = lambda s: re.sub(r"\s+", "", s)
print("flat concat == flat orig:", flat(joined) == flat(orig))

# --- structural checks ---
total_n = sum(n for n, _ in segs)
print("fragments:", len(frags), "sum n:", total_n)
assert total_n == 33, "sum n != 33"
assert all(t for t in frags), "empty segment found"

# --- cross-paragraph check: Pali sentence -> [段号] ---
# [2246]: 1-10, [2247]: 11-24, [2248]: 25-33
def para_of(s):
    return 2246 if s <= 10 else (2247 if s <= 24 else 2248)

start = 1
for i, (n, _) in enumerate(segs):
    end = start + n - 1
    pset = {para_of(s) for s in range(start, end + 1)}
    assert len(pset) == 1, f"fragment #{i} (Pali {start}-{end}) crosses wikipali paras {pset}"
    start = end + 1
print("cross-paragraph check: OK (no group crosses a wikipali 段号)")

# --- human-readable mapping ---
start = 1
for i, (n, _) in enumerate(segs):
    end = start + n - 1
    print(f"frag {i:2d}: n={n} Pali {start}-{end} [{para_of(start)}]  len={len(frags[i])}")
    start = end + 1

out = {"align": [{"n": n, "text": t} for (n, _), t in zip(segs, frags)]}
with open("/mnt/visuddhinanda/workspace/my-tipitaka/_align_2246.json", "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=None)
print("written _align_2246.json")
print(json.dumps(out, ensure_ascii=False))
