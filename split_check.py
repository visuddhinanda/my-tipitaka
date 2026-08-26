# -*- coding: utf-8 -*-
import json, sys

with open('/mnt/visuddhinanda/workspace/my-tipitaka/orig.txt', 'r', encoding='utf-8') as f:
    text = f.read()

# Boundary markers: end of each chunk except the last, in order of appearance.
boundaries = [
    'ပို့စေငြားအံ့၊',   # end ch1
    'ဆိုရာ၏၊',          # end ch2
    'ညွှန်းရမည်၊',      # end ch3
    'သတိပေးရမည်၊',     # end ch4
    'ကောင်း၏၊',         # end ch5 (first occurrence)
    'ရပ်ရမည်၊',         # end ch6
    'ကောင်း၏၊',         # end ch7 (second occurrence)
    'သင့်၏၊',           # end ch8
]

chunks = []
pos = 0
for i, b in enumerate(boundaries):
    idx = text.find(b, pos)
    if idx == -1:
        print("BOUNDARY NOT FOUND at step", i, repr(b))
        sys.exit(1)
    end = idx + len(b)
    chunks.append(text[pos:end])
    pos = end
chunks.append(text[pos:])

# Verification 1: concatenation equals original
joined = ''.join(chunks)
print("CONCAT OK:", joined == text)
print("TOTAL CHUNKS:", len(chunks))
print("CHARS original:", len(text), "joined:", len(joined))

# Verification 2: show chunks with lengths
for i, c in enumerate(chunks):
    print(f"--- chunk {i+1} (len {len(c)}) ---")
    print(c)

# n values: Pali coverage per chunk (must sum to 18)
ns = [2, 4, 3, 3, 1, 1, 1, 1, 2]
print("SUM n:", sum(ns))

# Build output JSON
align = [{"n": n, "text": c} for n, c in zip(ns, chunks)]
out = json.dumps({"align": align}, ensure_ascii=False)
print("JSON LEN:", len(out))
with open('/mnt/visuddhinanda/workspace/my-tipitaka/out.json', 'w', encoding='utf-8') as f:
    f.write(out)
print("---JSON---")
print(out)
