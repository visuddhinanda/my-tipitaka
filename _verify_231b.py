#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import json, re, sys

orig_path = "_orig_231b.txt"
align_path = "_align_231b.json"

with open(orig_path, encoding="utf-8") as f:
    orig = f.read()
# The original file: paragraphs joined by "\n". Rule: newline between blocks == space.
orig_norm = orig.replace("\n", " ")

with open(align_path, encoding="utf-8") as f:
    data = json.load(f)
al = data["align"]

texts = [a["text"] for a in al]
ns = [a["n"] for a in al]

# 1) no empty text
for i, t in enumerate(texts):
    assert t.strip() != "", f"empty text at index {i}"

# 2) sum of n == number of Pali sentences (37)
print("num segments:", len(al))
print("sum of n:", sum(ns))
assert sum(ns) == 37, "sum of n must equal 37"
assert all(n >= 1 for n in ns)

# 3) exact concatenation == original (newlines normalized to spaces)
joined = "".join(texts)
print("exact match (orig newline->space):", joined == orig_norm)
if joined != orig_norm:
    # find first diff
    for i, (a, b) in enumerate(zip(joined, orig_norm)):
        if a != b:
            print("first diff at char", i)
            print("joined :", repr(joined[max(0,i-40):i+40]))
            print("orig   :", repr(orig_norm[max(0,i-40):i+40]))
            break
    else:
        print("length diff:", len(joined), len(orig_norm))

# 4) also check with whitespace-agnostic comparison (strip all spaces) as a secondary check
strip_j = re.sub(r"\s+", "", joined)
strip_o = re.sub(r"\s+", "", orig)
print("whitespace-stripped match:", strip_j == strip_o)
if strip_j != strip_o:
    for i, (a, b) in enumerate(zip(strip_j, strip_o)):
        if a != b:
            print("first char diff (stripped) at", i)
            print("joined:", strip_j[max(0,i-30):i+30])
            print("orig  :", strip_o[max(0,i-30):i+30])
            break
    else:
        print("stripped length diff:", len(strip_j), len(strip_o))

print("OK")
