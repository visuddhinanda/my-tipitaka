# -*- coding: utf-8 -*-
"""cs_para 43 (paras 69-71, 15 Pali sentences) — build alignment by slicing the
authoritative mm text at semantic boundaries. No transcription is done by hand."""
import json

# --- load authoritative Burmese text ---
mm = None
with open('data/tasks/01_vinaya_01.jsonl', encoding='utf-8') as f:
    for line in f:
        d = json.loads(line)
        if d['cs_para'] == 43:
            mm = d['mm']
            n_pali = d['n_sent']
            break
assert mm is not None, 'cs_para 43 not found'
assert n_pali == 15, n_pali

# --- boundary markers: each marks the END of one chunk ---
markers = [
    "မှီဝဲကုန်၏။",                                   # chunk 1 : Pali 1+2 (merged: verbs fused)
    "ချဉ်းကပ်ကြပြီးလျှင် -\n",                        # chunk 2 : Pali 3
    "သံဃာတော်ကို မကဲ့ရဲ့ကြပါကုန်၊",               # chunk 3 : Pali 4
    "သူတစ်ပါးကို မကဲ့ရဲ့ပါကုန်၊",                   # chunk 4 : Pali 5
    "ဖြစ်ပါကုန်၏။\n",                                # chunk 5 : Pali 6
    "ကြိုးစားလျက်နေကြပါမည်။\n",                     # chunk 6 : Pali 7
    "လျှောက်ကြကုန်၏။\n",                             # chunk 7 : Pali 8
    "ဤအကြောင်းကို လျှောက်၏။\n",                   # chunk 8 : Pali 9+10 (merged: shared ချဉ်းကပ်၍)
    "အကြောင်းမဟုတ်အခွင့်မဟုတ်ဟု မိန့်တော်မူ၏၊",   # chunk 9 : Pali 11
    "ရဟန်းတို့ကို မိန့်တော်မူ၏။\n",                 # chunk 10: Pali 12
    "ပြုမပေးရ၊",                                      # chunk 11: Pali 13
    "ပြုပေးရမည်၊",                                    # chunk 12: Pali 14
]
ns = [2, 1, 1, 1, 1, 1, 1, 2, 1, 1, 1, 1, 1]           # chunk 13: Pali 15

# --- slice ---
chunks = []
pos = 0
for m in markers:
    i = mm.index(m, pos)
    chunks.append(mm[pos:i + len(m)])
    pos = i + len(m)
chunks.append(mm[pos:])

# --- move boundary whitespace to end of preceding chunk (workspace convention) ---
for i in range(len(chunks) - 1):
    ws = ''
    while chunks[i + 1] and chunks[i + 1][0] in ' \n':
        ws += chunks[i + 1][0]
        chunks[i + 1] = chunks[i + 1][1:]
    chunks[i] += ws

# --- verify ---
cat = ''.join(chunks)
assert cat == mm, 'CONCAT MISMATCH'
assert all(c.strip() for c in chunks), 'EMPTY CHUNK'
assert sum(ns) == n_pali, ('n sum', sum(ns), n_pali)
assert len(chunks) == len(ns)

print('OK: concatenation == mm; sum(n) =', sum(ns), '; entries =', len(chunks))

out = {"align": [{"n": n, "text": t} for n, t in zip(ns, chunks)]}
with open('align_43.json', 'w', encoding='utf-8') as f:
    json.dump(out, f, ensure_ascii=False)
print(json.dumps(out, ensure_ascii=False))
