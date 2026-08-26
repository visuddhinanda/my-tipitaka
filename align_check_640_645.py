# -*- coding: utf-8 -*-
import json

path = "/mnt/visuddhinanda/workspace/my-tipitaka/orig_640_645.txt"
raw = open(path, encoding="utf-8").read()

# Split on newlines; drop a single trailing empty element from final newline.
lines = raw.split("\n")
if lines and lines[-1] == "":
    lines = lines[:-1]

n_vals = [1, 1, 1, 1, 2, 1]

assert len(lines) == len(n_vals), (len(lines), len(n_vals))
assert all(t.strip() for t in lines), "empty segment found"
assert sum(n_vals) == 7, sum(n_vals)

# exact reconstruction: entries joined by "\n" must equal the original block
reconstructed = "\n".join(lines) + "\n"
assert reconstructed == raw, "reconstruction mismatch"
# joining with no separator equals original minus newlines (newlines-as-spaces rule)
assert "".join(lines) == raw.replace("\n", "")

align = [{"n": n, "text": t} for n, t in zip(n_vals, lines)]
out = json.dumps({"align": align}, ensure_ascii=False)
print(out)
open("/mnt/visuddhinanda/workspace/my-tipitaka/align_out_640_645.json", "w", encoding="utf-8").write(out)
