# -*- coding: utf-8 -*-
import json

with open("burmese_240_original.txt", encoding="utf-8") as f:
    raw = f.read()

# drop the trailing newline artifact at end of file
if raw.endswith("\n"):
    raw = raw[:-1]

lines = raw.split("\n")

# rule: newlines between Burmese blocks count as spaces
normalized_original = raw.replace("\n", " ")
rejoined = " ".join(lines)

assert rejoined == normalized_original, "rejoin mismatch"
assert len(lines) == 17, "expected 17 lines"
assert all(len(ln.strip()) > 0 for ln in lines), "empty line found"

entries = [{"n": 1, "text": ln} for ln in lines]
assert sum(e["n"] for e in entries) == 17  # 17 Pali sentences

out = {"align": entries}
with open("align_240.json", "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False)

print("original chars (incl newlines):", len(raw))
print("normalized chars (newlines->spaces):", len(normalized_original))
print("num entries:", len(entries))
print("n sum:", sum(e["n"] for e in entries))
print("OK")
