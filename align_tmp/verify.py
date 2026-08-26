import json

with open('input.txt', encoding='utf-8') as f:
    content = f.read()

lines = content.split('\n')
assert len(lines) == 16, f"expected 16 lines, got {len(lines)}"
L1, L2, L3, L4, L5, L6, L7, L8, L9, L10, L11, L12, L13, L14, L15, L16 = lines

def seg(line, markers):
    segs = []
    start = 0
    for m in markers:
        i = line.index(m, start)
        end = i + len(m)
        segs.append(line[start:end])
        start = end
    segs.append(line[start:])
    return segs

# markers include the trailing space so it stays with the previous segment;
# a leading space is then added to the next entry to keep concatenation exact.
M_A = ["ဖဲသွား၏၊ ", "ဆောက်လုပ်ကုန်၏၊ ", "တစ်ဖန်ဆောက်ရမည်၊ "]   # L1
M_B = ["ဖဲသွား၏၊ ", "ဆောက်လုပ်ကုန်၏၊ ", "တစ်ဖန် ဆောက်ရမည်၊ "]  # L5, L9, L13
M_C = ["ဖဲသွား၏၊ "]                                            # L16

s1 = seg(L1, M_A)
s5 = seg(L5, M_B)
s9 = seg(L9, M_B)
s13 = seg(L13, M_B)
s16 = seg(L16, M_C)

assert len(s1) == 4 and len(s5) == 4 and len(s9) == 4 and len(s13) == 4 and len(s16) == 2

def entries_for(s, pe_lines, tail_n):
    # s: segments of a main line [quote-block, hut-description, if-come, if-not-give(+pe)]
    # returns list of (n, text); tail segment merges pe lines with '\n' preserved
    e = []
    e.append((2, s[0].rstrip(' ')))           # sentences 1-2 (quote inverted)
    e.append((1, ' ' + s[1].strip(' ')))      # sentence 3
    e.append((1, ' ' + s[2].strip(' ')))      # sentence 4
    tail = ' ' + s[3].strip(' ')
    for pl in pe_lines:
        tail += '\n' + pl
    tail += '\n'
    e.append((tail_n, tail))                  # sentence 5/10/15/20 incl. pe expansions
    return e

entries = []
entries += entries_for(s1, [L2, L3, L4], 1)      # [1553] -> Pali 1-5
entries += entries_for(s5, [L6, L7, L8], 1)      # [1554] -> Pali 6-10
entries += entries_for(s9, [L10, L11, L12], 1)   # [1555] -> Pali 11-15
entries += entries_for(s13, [L14, L15], 1)       # [1556] -> Pali 16-20
# [1557] -> Pali 21-23 : only two chunks (quote-block n=2, hut-description n=1)
entries.append((2, s16[0].rstrip(' ')))          # sentences 21-22
entries.append((1, ' ' + s16[1].strip(' ')))     # sentence 23

total_n = sum(n for n, _ in entries)
assert total_n == 23, f"sum n = {total_n}, expected 23"
assert len(entries) == 18

joined = ''.join(t for _, t in entries)
assert joined == content, "CONCATENATION MISMATCH"

print("OK: 18 entries, sum n =", total_n, ", byte-exact concatenation verified")
for i, (n, t) in enumerate(entries, 1):
    print(f"--- [{i}] n={n} ---")
    print(t)

out = {"align": [{"n": n, "text": t} for n, t in entries]}
with open('output.json', 'w', encoding='utf-8') as f:
    json.dump(out, f, ensure_ascii=False)
print("JSON written to output.json")
