# -*- coding: utf-8 -*-
import json

with open('burmese_1565.txt', encoding='utf-8') as f:
    raw = f.read()

if raw.endswith('\n'):
    raw = raw[:-1]  # 去掉文件末尾换行（非原文内容）

# 换行当作空格处理（题目允许），其余字符一个不动
text = raw.replace('\n', ' ')

def find_end(anchor, start):
    i = text.index(anchor, start)
    return i + len(anchor)

# 各切分点（缅译连续片段边界）
c1 = find_end('သီတင်းသုံးနေတော်မူသောအခါ', 0)              # 巴利1 结尾
c2 = find_end('ဟုလျှောက်၏။', c1)                            # 巴利2+3 结尾
c3 = find_end('ဖြတ်စေ၏။', c2)                               # 巴利4 结尾
c4 = find_end('ပြောဆိုကြကုန်၏။', c3)                        # 巴利5+6+7 结尾（第一次出现）
c5 = find_end('ကြားကြကုန်၏၊', c4)                           # 巴利8 结尾
c6 = find_end('ပြောဆိုကြကုန်၏။', c5)                        # 巴利9+10 结尾（第二次出现）
c7 = find_end('စိစစ်မေးမြန်းတော်မူ၏။', c6)                  # 巴利11 结尾
c8 = find_end('(လျှောက်၏)။', c7)                             # 巴利12 结尾
c9 = find_end('ဖြတ်စေဘိသနည်း၊', c8)                          # 巴利13 结尾
c10 = find_end('မှတ်ထင်ခြင်းရှိကြကုန်၏၊', c9)                # 巴利14 结尾
c11 = len(text)                                                # 巴利15 结尾

bounds = [0, c1, c2, c3, c4, c5, c6, c7, c8, c9, c10, c11]
segs = [text[bounds[i]:bounds[i + 1]] for i in range(11)]
ns = [1, 2, 1, 3, 1, 2, 1, 1, 1, 1, 1]

# 校验：n 之和 = 巴利句总数 15；拼接完全还原原文；无空条目
assert sum(ns) == 15, sum(ns)
assert ''.join(segs) == text
assert all(s.strip() for s in segs), 'empty segment!'
assert all(s == s for s in segs)

result = {'align': [{'n': ns[i], 'text': segs[i]} for i in range(11)]}
out = json.dumps(result, ensure_ascii=False)
print(out)
