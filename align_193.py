# -*- coding: utf-8 -*-
"""cs_para 193 (wikipali 段落 533) 缅译对齐。

从 md 源文件提取该段缅译原文（避免转写错误），按语义切成 8 条：
  1 : 巴利 1            (n=1)
  2 : 巴利 2            (n=1)
  3 : 巴利 3            (n=1)
  4 : 巴利 4-6          (n=3)  引语框架 etadahosi 的动词在引语之后 → 并句
  5 : 巴利 7-9          (n=3)  evamāhaṃsu 框架动词在引语之后 → 并句
  6 : 巴利 10-13        (n=4)  evamāhaṃsu 框架动词在引语之后 → 并句
  7 : 巴利 14-20        (n=7)  evamāhaṃsu 框架动词在引语之后 → 并句
  8 : 巴利 21           (n=1)
n 之和 = 21 = 巴利句总数。
换行按题目允许当作空格处理；其余字符一个不动，拼接完全还原原文。
"""
import json

# ---------- 1. 从 md 源提取 cs_para 193 的缅译块 ----------
with open('md/01_vinaya_01.md', encoding='utf-8') as f:
    lines = f.read().split('\n')

i = lines.index('@@ 193')
j = lines.index('<!--page-->', i)
block_lines = [ln.rstrip('\r') for ln in lines[i + 1:j]]
block_lines = [ln for ln in block_lines if ln.strip()]   # 去空白行
raw = '\n'.join(block_lines)
if raw.endswith('\n'):
    raw = raw[:-1]

# 换行当作空格处理（题目第 5 条允许），其余一字不动
text = raw.replace('\n', ' ')

# ---------- 2. 锚点定位（顺序查找，保证唯一性） ----------
def find(anchor, start):
    p = text.index(anchor, start)
    return p

starts = [0]
starts.append(find('မြင်ဖူးကာမျှ', starts[-1]))               # 条2 起点
starts.append(find('ထိုအခါ ဝဇ္ဇီတိုင်းသည်', starts[-1]))      # 条3 起点
starts.append(find('ထိုအခါ ရဟန်းတို့အား-', starts[-1]))      # 条4 起点
starts.append(find('အချို့သော ရဟန်းတို့က-', starts[-1]))     # 条5 起点（第1次）
starts.append(find('အချို့သော ရဟန်းတို့က-', starts[-1] + 1)) # 条6 起点（第2次）
starts.append(find('အချို့သော ရဟန်းတို့က-', starts[-1] + 1)) # 条7 起点（第3次）
starts.append(find('ငါ့သျှင်တို့ လူတို့အား', starts[-1]))     # 条8 起点
starts.append(len(text))

segs = [text[starts[k]:starts[k + 1]] for k in range(len(starts) - 1)]
ns = [1, 1, 1, 3, 3, 4, 7, 1]

# ---------- 3. 硬性校验 ----------
assert len(segs) == 8 and len(ns) == 8
assert sum(ns) == 21, sum(ns)                    # n 之和 = 巴利句总数
assert ''.join(segs) == text                     # 拼接完全还原原文
assert all(s.strip() for s in segs)              # 无空条目
assert all(starts[k] < starts[k + 1] for k in range(len(starts) - 1))

# 目视核对（与巴利句对应）
for k, (n, s) in enumerate(zip(ns, segs), 1):
    print(f'--- [{k}] n={n} len={len(s)} ---')
    print(s)
    print()

result = {'align': [{'n': ns[k], 'text': segs[k]} for k in range(8)]}
out = json.dumps(result, ensure_ascii=False, separators=(',', ':'))
with open('align_193.json', 'w', encoding='utf-8') as f:
    f.write(out)
print('JSON LENGTH:', len(out))
print(out)
