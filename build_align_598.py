# -*- coding: utf-8 -*-
import json

with open('orig_598_603.txt', encoding='utf-8') as f:
    content = f.read()

lines = content.rstrip('\n').split('\n')
assert len(lines) == 5, f"expected 5 paragraphs, got {len(lines)}"
assert all(line.strip() for line in lines), "empty line found"
assert '\n'.join(lines) == content.rstrip('\n'), "round-trip mismatch"

align = [{"n": 1, "text": line} for line in lines]
out = json.dumps({"align": align}, ensure_ascii=False)
print(out)

with open("align_result_598_603.json", "w", encoding="utf-8") as f:
    f.write(out)
