# -*- coding: utf-8 -*-
# Fix for cs_para 242: split the bracketed tail block (sentences 17-25,
# paragraphs [870]-[877]) into 8 within-paragraph entries.
# Checks:
#  1) concatenation of entries equals the original text exactly
#  2) sum of n == 25
#  3) no empty entries
#  4) every entry covers sentences of a single paragraph only

import json, ast

# --- reuse the exact texts already verified in the previous script ---
src = open('verify_align.py', encoding='utf-8').read()
module = ast.parse(src)
entries_old = None
orig = None
for node in ast.walk(module):
    if isinstance(node, ast.Assign):
        for t in node.targets:
            if isinstance(t, ast.Name) and t.id == 'entries':
                entries_old = ast.literal_eval(node.value)
            elif isinstance(t, ast.Name) and t.id == 'original':
                orig = ast.literal_eval(node.value)
assert entries_old is not None and orig is not None, "could not parse verify_align.py"
assert len(entries_old) == 17 and entries_old[16][0] == 9, "unexpected old entries"

# --- split the bracketed tail block into 8 pieces (one per paragraph) ---
bracket_text = entries_old[16][1]
tail = [
    (1, "[ဒုမူ"),                    # s17 [870]
    (1, "ခဏ္ဍစက်"),                  # s18 [871]
    (1, "ဒုမူ"),                     # s19 [872]
    (1, "ဗဒ္ဓစက်တို့ကို"),           # s20 [873]
    (2, "အကျဉ်းချုံးအပ်၏။"),        # s21+s22 [874]
    (1, "တိမူ။ပ။"),                 # s23 [875]
    (1, "နဝမူတို့ကိုလည်း ထို့အတူ"),   # s24 [876]
    (1, "အကျယ်ချဲ့အပ်၏]။"),        # s25 [877]
]
assert ' '.join(t for _, t in tail) == bracket_text, "tail pieces do not tile the bracketed block"

entries = entries_old[:16] + tail
assert len(entries) == 24

# --- check 1: concatenation vs original (newline->space canonical check) ---
joined_nonewline = ''.join(t for _, t in entries)
orig_flat = orig.replace('\n', '')
# whitespace-insensitive character-order check: no character lost or added
def strip_ws(s):
    return s.replace(' ', '').replace('\n', '')
if strip_ws(joined_nonewline) != strip_ws(orig_flat):
    for i, (a, b) in enumerate(zip(strip_ws(joined_nonewline), strip_ws(orig_flat))):
        if a != b:
            print("First diff at", i)
            print("JOIN:", repr(strip_ws(joined_nonewline)[max(0, i-40):i+40]))
            print("ORIG:", repr(strip_ws(orig_flat)[max(0, i-40):i+40]))
            break
    raise SystemExit("MISMATCH (character sequence)")
print("check 1a OK: same character sequence (whitespace-insensitive)")

joined_space = ' '.join(t for _, t in entries)
orig_spaced = ' '.join(orig.split('\n'))
if joined_space != orig_spaced:
    for i, (a, b) in enumerate(zip(joined_space, orig_spaced)):
        if a != b:
            print("First diff at", i)
            print("JOIN:", repr(joined_space[max(0, i-40):i+40]))
            print("ORIG:", repr(orig_spaced[max(0, i-40):i+40]))
            break
    raise SystemExit("MISMATCH (newline -> space)")
print("check 1b OK: concatenation == original (newlines as spaces)")

# --- check 2: sum of n == 25 ---
total = sum(n for n, _ in entries)
print("sum of n =", total)
assert total == 25, "sum of n must be 25"

# --- check 3: no empty entry ---
for i, (n, t) in enumerate(entries, 1):
    assert t.strip() != '', f"empty entry {i}"
print("check 3 OK: no empty entries")

# --- check 4: each entry covers sentences of a single paragraph ---
sent_para = {1: 854, 2: 855, 3: 856, 4: 857, 5: 858, 6: 859, 7: 860, 8: 861,
             9: 862, 10: 863, 11: 864, 12: 865, 13: 866, 14: 867, 15: 868,
             16: 869, 17: 870, 18: 871, 19: 872, 20: 873, 21: 874, 22: 874,
             23: 875, 24: 876, 25: 877}
idx = 1
for i, (n, _) in enumerate(entries, 1):
    paras = {sent_para[s] for s in range(idx, idx + n)}
    assert len(paras) == 1, f"entry {i} crosses paragraphs {paras} (s{idx}..s{idx+n-1})"
    idx += n
assert idx - 1 == 25
print("check 4 OK: every entry stays within one paragraph")

# --- dump final JSON ---
result = {"align": [{"n": n, "text": t} for n, t in entries]}
with open("_align_242.json", "w", encoding="utf-8") as f:
    json.dump(result, f, ensure_ascii=False)
print(json.dumps(result, ensure_ascii=False))
