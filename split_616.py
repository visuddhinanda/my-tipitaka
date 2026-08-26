import re, json

with open("burmese_616.txt", encoding="utf-8") as f:
    text = f.read()

if text.endswith("\n"):
    text = text[:-1]
orig = text

assert text.count("သင့်၏။") == 26, f"expected 26 sentence-enders, got {text.count('သင့်၏။')}"

# insert a marker after each sentence-final "သင့်၏။" that is followed by space/newline
M = "\uE000"
marked = re.sub(r"သင့်၏။(?= |\n)", "သင့်၏။" + M, text)

parts = marked.split(M)
segs = [p for p in parts]  # each part keeps its trailing သင့်၏။; separator stays at start of next part

assert len(segs) == 26, f"expected 26 segments, got {len(segs)}"

# move leading separator (space/newline) of each segment to the end of the previous segment
for i in range(1, len(segs)):
    m = re.match(r"^([ \n]+)", segs[i])
    if m:
        ws = m.group(1)
        segs[i] = segs[i][len(ws):]
        segs[i-1] = segs[i-1] + ws

assert "".join(segs) == orig, "reconstruction mismatch"

for i, s in enumerate(segs, 1):
    assert s.strip(), f"empty segment {i}"
    assert s.strip().endswith("သင့်၏။"), f"segment {i} does not end with သင့်၏။ : {s[-40:]!r}"

print("OK: 26 segments, reconstruction exact")
for i, s in enumerate(segs, 1):
    print(f"{i:2d}: {s}")

align = [{"n": 1, "text": s} for s in segs]
print()
print(json.dumps({"align": align}, ensure_ascii=False))
