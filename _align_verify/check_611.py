# -*- coding: utf-8 -*-
import json, sys

orig = open('original_611.txt', encoding='utf-8').read()
data = json.load(open('result_611.json', encoding='utf-8'))
entries = data['align']

texts = [e['text'] for e in entries]
joined = ''.join(texts)
ns = [e['n'] for e in entries]

print('entries:', len(entries))
print('n list:', ns)
print('n sum:', sum(ns), '(must be 13)')
print('no empty text:', all(t.strip() != '' for t in texts))
print('exact match:', joined == orig)
print('len joined:', len(joined), 'len orig:', len(orig))

if joined != orig:
    for i, (a, b) in enumerate(zip(joined, orig)):
        if a != b:
            print('first diff at char', i)
            print('joined:', repr(joined[max(0, i-25):i+25]))
            print('orig  :', repr(orig[max(0, i-25):i+25]))
            break
    else:
        # one is a prefix of the other
        print('prefix relation; joined longer:', len(joined) > len(orig))
        print('joined tail:', repr(joined[len(orig)-30:]))
        print('orig tail  :', repr(orig[len(orig)-30:]))
