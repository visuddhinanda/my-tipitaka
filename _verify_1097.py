#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import json, sys

SRC = "_orig_1097.txt"
ALIGN = "_align_1097.json"

with open(SRC, encoding="utf-8") as f:
    src = f.read()
# rule: line breaks between Burmese blocks treated as spaces
src_norm = " ".join(line.strip() for line in src.splitlines() if line.strip())

with open(ALIGN, encoding="utf-8") as f:
    data = json.load(f)

align = data["align"]
texts = [e["text"] for e in align]
ns = [e["n"] for e in align]

joined = " ".join(texts)

print("num entries:", len(align))
print("sum n:", sum(ns))
print("all n>=1:", all(n >= 1 for n in ns))
print("no empty texts:", all(t.strip() for t in texts))
print("concatenation == source (newlines->spaces):", joined == src_norm)

if joined != src_norm:
    a, b = src_norm, joined
    for i, (ca, cb) in enumerate(zip(a, b)):
        if ca != cb:
            print("first diff at char", i)
            print("src :", repr(a[max(0, i-40):i+40]))
            print("join:", repr(b[max(0, i-40):i+40]))
            break
    if len(a) != len(b):
        print("length diff:", len(a), len(b))
    sys.exit(1)
print("OK")
