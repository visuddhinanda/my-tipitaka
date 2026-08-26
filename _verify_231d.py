#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import json

with open('_orig_231d.txt', encoding='utf-8') as f:
    orig = f.read()

with open('_align_231d.json', encoding='utf-8') as f:
    data = json.load(f)

items = data['align']
segs = [it['text'] for it in items]
concat = ''.join(segs)

print('num segments:', len(segs))
print('total n:', sum(it['n'] for it in items), '(must be 51)')
print('empty texts:', sum(1 for s in segs if not s.strip()))

if concat == orig:
    print('RESULT: CONCAT == ORIGINAL (exact match)')
else:
    print('RESULT: MISMATCH')
    n = min(len(concat), len(orig))
    for i in range(n):
        if concat[i] != orig[i]:
            print('first diff at index', i)
            print('concat ctx:', repr(concat[max(0,i-30):i+30]))
            print('orig   ctx:', repr(orig[max(0,i-30):i+30]))
            break
    else:
        print('prefix matches; lengths differ:', len(concat), len(orig))
        if len(concat) > len(orig):
            print('concat tail:', repr(concat[len(orig):len(orig)+40]))
        else:
            print('orig tail:', repr(orig[len(concat):len(concat)+40]))
