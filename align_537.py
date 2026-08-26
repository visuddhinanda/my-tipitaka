# -*- coding: utf-8 -*-
"""cs_para 537 (wikipali 段落 2117-2120) 缅译对齐。

从 md 源文件提取该段缅译原文（避免转写错误），按语义切成 34 条。
n 之和 = 55 = 巴利句总数。换行按题目允许当作空格处理；其余字符一个不动。
"""
import json, re

# ---------- 1. 从 md 源提取 @@ 537 块的缅译原文 ----------
with open('md/01_vinaya_01.md', encoding='utf-8') as f:
    lines = f.read().split('\n')

i = lines.index('@@ 537')
j = next(k for k in range(i + 1, len(lines)) if lines[k].startswith('@@ '))
block = [ln for ln in lines[i + 1:j] if ln.strip() and not ln.startswith('<!--page-->') and not ln.startswith('####')]
text = '\n'.join(block)

# ---------- 2. 锚点定位（顺序查找，保证唯一性） ----------
def find(anchor, start):
    p = text.index(anchor, start)
    return p

starts = [0]
starts.append(find('သာကီဝင်မင်းသား အသျှင်ဥပနန္ဒ၏', starts[-1]))          # 条2 s2-3
starts.append(find('ထိုအခါ ထိုတမန်သည် သာကီဝင်မင်းသား', starts[-1]))   # 条3 s4
starts.append(find('သာကီဝင်မင်းသားအသျှင်ဥပနန္ဒကို', starts[-1]))        # 条4 s5-7
starts.append(find('ဤသို့ ဆိုလတ်သော် သာကီဝင်မင်းသားအသျှင်ဥပနန္ဒသည်', starts[-1]))  # 条5 s8-9
starts.append(find('ဤသို့ ဆိုလတ်သော်ထိုတမန်သည်', starts[-1]))          # 条6 s10-11
starts.append(find('ထိုအခါ ဥပါသကာ တစ်ယောက်သည်', starts[-1]))         # 条7 s12
starts.append(find('ထိုအခါ သာကီဝင်မင်းသား အသျှင်ဥပနန္ဒသည် ထိုတမန်ကို', starts[-1]))  # 条8 s13-14
starts.append(find('ထိုအခါ ထိုတမန်သည် ထိုဥပါသကာကို', starts[-1]))     # 条9 s15
starts.append(find("သာကီဝင်မင်းသား အသျှင်ဥပနန္ဒကို ''အသျှင်ဘုရား", starts[-1]))  # 条10 s16-18
starts.append(find('ထိုအခါ ထိုအမတ်ကြီးသည်', starts[-1]))               # 条11 s19-20
starts.append(find('ထိုအခါ၌ သာကီဝင်မင်းသား', starts[-1]))              # 条12 s21
starts.append(find('နှစ်ကြိမ်မြောက်လည်း ထိုအမတ်ကြီးသည်', starts[-1]))  # 条13 s22-23
starts.append(find('နှစ်ကြိမ်မြောက်လည်း သာကီဝင်မင်းသား', starts[-1]))  # 条14 s24
starts.append(find('သုံးကြိမ်မြောက်လည်း', starts[-1]))                   # 条15 s25-26
starts.append(find('ထိုစဉ်အခါ၌', starts[-1]))                            # 条16 s27
starts.append(find('နိဂုံးသားအပေါင်းသည်လည်း', starts[-1]))              # 条17 s28-29
starts.append(find('ထိုအခါသာကီဝင်မင်းသား', starts[-1]))                 # 条18 s30
starts.append(find('ထိုဥပါသကာအား-', starts[-1]))                         # 条19 s31-32
starts.append(find('အသျှင်ဘုရား အကျွန်ုပ်တို့အား', starts[-1]))         # 条20 s33
starts.append(find('နိဂုံးသားအပေါင်းကလည်း', starts[-1]))                 # 条21 s34-35
starts.append(find("''ဒါယကာ ငါ့အား", starts[-1]))                       # 条22 s36
starts.append(find('ထိုအခါ ထိုဥပါသကာသည်', starts[-1]))                 # 条23 s37
starts.append(find('လူတို့သည်ထိုဥပါသကာကို', starts[-1]))               # 条24 s38-39
starts.append(find('ထိုအခါ ထိုဥပါသကာသည် ထိုလူတို့အား', starts[-1]))   # 条25 s40
starts.append(find('လူတို့သည် ဤသာကီဝင်မင်းသား', starts[-1]))          # 条26 s41-45
starts.append(find('ရဟန်းတို့သည် ကဲ့ရဲ့ရှုတ်ချ', starts[-1]))           # 条27 s46
starts.append(find('အလိုနည်းသော ရဟန်းတို့သည်', starts[-1]))            # 条28 s47-49
starts.append(find('ထိုအခါ ရဟန်းတို့သည်', starts[-1]))                  # 条29 s50
starts.append(find("''ဥပနန္ဒ", starts[-1]))                                # 条30 s51
starts.append(find('မှန်ပါသည်', starts[-1]))                               # 条31 s52
starts.append(find('ဘုန်းတော်ကြီးသော မြတ်စွာဘုရားသည် ကဲ့ရဲ့တော်မူ၏', starts[-1]))  # 条32 s53
starts.append(find("'အသျှင်ဘုရား ယနေ့", starts[-1]))                     # 条33 s54
starts.append(find('(မဂ်ဖိုလ်မှ)', starts[-1]))                            # 条34 s55
starts.append(len(text))

segs = [text[starts[k]:starts[k + 1]] for k in range(len(starts) - 1)]
ns = [1, 2, 1, 3, 2, 2, 1, 2, 1, 3,
      2, 1, 2, 1, 2,
      1, 2, 1, 2, 1, 2, 1, 1, 2,
      1, 5, 1, 3, 1, 1, 1, 1, 1, 1]

# ---------- 3. 硬性校验 ----------
assert len(segs) == len(ns) == 34
assert sum(ns) == 55, sum(ns)                    # n 之和 = 巴利句总数 (55)
assert ''.join(segs) == text                     # 拼接完全还原原文
assert all(s.strip() for s in segs)              # 无空条目
assert all(starts[k] < starts[k + 1] for k in range(len(starts) - 1))
# 合并不跨段号 [2117]/[2118]/[2119]/[2120]
groups = {'2117': (1, 18), '2118': (19, 26), '2119': (27, 39), '2120': (40, 55)}
seg_ranges = [(1, 1), (2, 3), (4, 4), (5, 7), (8, 9), (10, 11), (12, 12), (13, 14), (15, 15), (16, 18),
              (19, 20), (21, 21), (22, 23), (24, 24), (25, 26),
              (27, 27), (28, 29), (30, 30), (31, 32), (33, 33), (34, 35), (36, 36), (37, 37), (38, 39),
              (40, 40), (41, 45), (46, 46), (47, 49), (50, 50), (51, 51), (52, 52), (53, 53), (54, 54), (55, 55)]
for (a, b), (n, (r1, r2)) in zip(seg_ranges, zip(ns, seg_ranges)):
    ok = any(r1 >= lo and r2 <= hi for (lo, hi) in groups.values())
    assert ok, (a, (r1, r2))
# 序号连续且完整覆盖 1..55
covered = sorted(x for (a, b) in seg_ranges for x in range(a, b + 1))
assert covered == list(range(1, 56))

# ---------- 4. 字符统计（与校验方 4053 对照） ----------
print('len(text)                  =', len(text))
print('len(text.replace(chr(10)," ")) =', len(text.replace('\n', ' ')))
print('len(text) no newline       =', len(text.replace('\n', '')))
print('len(text) no space         =', len(text.replace(' ', '').replace('\n', '')))
print('num segments               =', len(segs))

# ---------- 5. 输出 ----------
for k, (n, s) in enumerate(zip(ns, segs), 1):
    print(f'--- [{k}] n={n} len={len(s)} ---')
    print(s)
    print()

result = {'align': [{'n': ns[k], 'text': segs[k]} for k in range(len(segs))]}
out = json.dumps(result, ensure_ascii=False, separators=(',', ':'))
with open('align_537.json', 'w', encoding='utf-8') as f:
    f.write(out)
print('JSON LENGTH:', len(out))
print(out)
