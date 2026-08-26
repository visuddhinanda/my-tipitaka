#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build the 565 alignment: slice the exact Burmese original into contiguous
pieces (one per Pali-sentence group), verify byte-exact reconstruction,
verify n-sum == 46, then emit the JSON."""
import json

with open("_orig_565.txt", encoding="utf-8") as f:
    orig = f.read()

# (n, end_marker) for each piece, in order. Each marker ends the piece.
# Boundary newlines are appended to the preceding piece.
PIECES = [
    (1, "သီတင်းသုံးနေတော်မူသောအခါ"),                    # Pali 1
    (3, "မချဉ်းကပ်ရ''ဟု မိန့်တော်မူ၏။"),               # Pali 2-4
    (1, "မချဉ်းကပ်ပေ။"),                                 # Pali 5
    (4, "ကတိကဝတ်ကို ပြု၏။"),                            # Pali 6-9
    (1, "မြတ်စွာဘုရားထံသို့ ချဉ်းကပ်၍"),              # Pali 10
    (1, "တစ်ခုသော နေရာ၌ ထိုင်၏။"),                    # Pali 11
    (1, "အလေ့အထပင် ဖြစ်၏။"),                          # Pali 12
    (2, "လာခဲ့ကြရ၏လော''ဟု မေးတော်မူ၏။"),            # Pali 13-14
    (1, "မျှတကြပါသည် မြတ်စွာဘုရား၊"),                # Pali 15
    (1, "လာခဲ့ကြရပါသည်ဟု (လျှောက်၏)။"),             # Pali 16
    (1, "အနီး၌ထိုင်နေ၏၊"),                              # Pali 17
    (2, "နှစ်သက်စေကုန်၏လော''ဟု မိန့်တော်မူ၏။"),     # Pali 18-19
    (1, "မနှစ်သက်စေနိုင်ကြပါဟု (လျှောက်၏)။"),        # Pali 20
    (1, "(မေးတော်မူရာ)"),                                # Pali 21
    (1, "ပံ့သကူ ဆောင်ပါသည်၊"),                        # Pali 22
    (1, "ဆောင်ရပါသည်ဟု (လျှောက်၏)။"),                # Pali 23
    (3, "အဘယ်သို့ဆုံးမသနည်း''ဟု မေးတော်မူ၏။"),      # Pali 24-26
    (3, "ရဟန်းပြုပေးမည်''ဟု ဆိုပါသည်၊"),            # Pali 27-29
    (1, "ရဟန်းပြုမပေးပါ။"),                             # Pali 30
    (3, "နိဿရည်းပေးမည်''ဟု ဆိုပါသည်၊"),             # Pali 31-33
    (1, "နိဿရည်း မပေးပါ၊"),                            # Pali 34
    (1, "ဤသို့ဆုံးမပါသည်ဟု (လျှောက်၏)။"),            # Pali 35
    (1, "ကောင်းစွ ကောင်းစွ၊"),                          # Pali 36
    (1, "ဆုံးမပေ၏၊"),                                    # Pali 37
    (1, "(မေးတော်မူပြန်ရာ)။"),                          # Pali 38
    (1, "မသိပါဟု (လျှောက်၏)။"),                        # Pali 39
    (4, "ပြုထား၏ဟု (မိန့်တော်မူ၏)။"),                 # Pali 40-43
    (1, "ကျင့်ကြပါကုန်၏ဟု (လျှောက်၏)။"),            # Pali 44
    (1, "ကျင့်ရမည်၊"),                                   # Pali 45
    (1, "ခွင့်ပြုတော်မူ၏။"),                             # Pali 46
]

texts = []
pos = 0
for idx, (n, marker) in enumerate(PIECES):
    if idx == len(PIECES) - 1:
        end = len(orig)  # last piece runs to the end of the text
    else:
        found = orig.find(marker, pos)
        assert found != -1, f"marker {idx} not found: {marker!r}"
        end = found + len(marker)
        # attach the paragraph newline (if any) to the preceding piece
        if end < len(orig) and orig[end] == "\n":
            end += 1
    texts.append(orig[pos:end])
    pos = end

# --- verification ---
joined = "".join(texts)
assert joined == orig, "CONCATENATION MISMATCH"
nsum = sum(n for n, _ in PIECES)
assert nsum == 46, f"n sum = {nsum}, expected 46"
for i, t in enumerate(texts):
    assert t.strip() != "", f"empty piece {i}"

# print a human-readable check
for i, ((n, m), t) in enumerate(zip(PIECES, texts), 1):
    print(f"[{i:02d}] n={n} len={len(t)} :: {t[:40]}...{t[-20:]}")

result = {"align": [{"n": n, "text": t} for (n, _), t in zip(PIECES, texts)]}
with open("_align_565.json", "w", encoding="utf-8") as f:
    json.dump(result, f, ensure_ascii=False)
print("\n--- JSON ---")
print(json.dumps(result, ensure_ascii=False))
