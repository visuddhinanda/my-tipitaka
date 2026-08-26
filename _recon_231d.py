#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import json

with open('_orig_231d.txt', encoding='utf-8') as f:
    orig = f.read()

with open('_align_231d.json', encoding='utf-8') as f:
    data = json.load(f)

items = data['align']
ns = [it['n'] for it in items]

def norm(s):
    return s.strip()  # drop boundary whitespace (incl. \n) for matching

segs_norm = [norm(it['text']) for it in items]

pos = 0
out = []
ok = True
for i, sn in enumerate(segs_norm):
    if not sn:
        print('EMPTY NORMALIZED SEGMENT', i)
        ok = False
        continue
    idx = orig.find(sn, pos)
    if idx < 0:
        print('SEGMENT', i, 'NOT FOUND at pos', pos)
        print(' seg head:', repr(sn[:60]))
        print(' ctx:    ', repr(orig[pos:pos+80]))
        ok = False
        break
    end = idx + len(sn)
    # absorb following whitespace (space/newline) into this segment
    j = end
    while j < len(orig) and orig[j] in ' \n':
        j += 1
    out.append(orig[pos:j])
    pos = j

if ok:
    if pos != len(orig):
        print('TAIL NOT CONSUMED:', repr(orig[pos:pos+40]))
        ok = False
    else:
        concat = ''.join(out)
        print('reconstructed == orig:', concat == orig)
        print('num segments:', len(out))
        print('total n:', sum(ns))
        for i, s in enumerate(out):
            if not s:
                print('EMPTY SEGMENT', i)
                ok = False
        if ok:
            result = {"align": [{"n": n, "text": t} for n, t in zip(ns, out)]}
            with open('_align_231d_corrected.json', 'w', encoding='utf-8') as f:
                json.dump(result, f, ensure_ascii=False, indent=1)
            print('written _align_231d_corrected.json')
            print(json.dumps(result, ensure_ascii=False))
