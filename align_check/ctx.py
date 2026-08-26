# -*- coding: utf-8 -*-
with open('/mnt/visuddhinanda/workspace/my-tipitaka/align_check/original.txt', encoding='utf-8') as f:
    original = f.read().rstrip("\n")
norm = original.replace("\n", " ")
idxs = [194,368,500,606,1087,1186,1410,1754,2231,2314,2419,2819,3157,3232,3289,3334]
for i in idxs:
    print(i, repr(norm[i-25:i+15]))
