# -*- coding: utf-8 -*-
import difflib
with open('/mnt/visuddhinanda/workspace/my-tipitaka/align_check/original.txt', encoding='utf-8') as f:
    original = f.read()
import json
with open('/mnt/visuddhinanda/workspace/my-tipitaka/align_check/result.json', encoding='utf-8') as f:
    data = json.load(f)
joined = "".join(e["text"] for e in data["align"])
norm = original.replace("\r\n", "\n").replace("\n", " ")
sm = difflib.SequenceMatcher(None, norm, joined, autojunk=False)
for tag, i1, i2, j1, j2 in sm.get_opcodes():
    if tag != 'equal':
        print(tag, "orig[%d:%d]=%r" % (i1, i2, norm[i1:i2]), "join[%d:%d]=%r" % (j1, j2, joined[j1:j2]))
