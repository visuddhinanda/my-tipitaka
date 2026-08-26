# -*- coding: utf-8 -*-
"""cs_para 539 (wikipali 段落 2122-2134) 缅译对齐。

从 md 源文件提取该段缅译原文（避免转写错误），按语义切成 35 条。
n 之和 = 49 = 巴利句总数。换行按题目允许当作空格处理；其余字符一个不动。
"""
import json

# ---------- 1. 从 md 源提取 @@ 539 块的缅译原文 ----------
with open('md/01_vinaya_01.md', encoding='utf-8') as f:
    lines = f.read().split('\n')

i = lines.index('@@ 539')
j = next(k for k in range(i + 1, len(lines)) if lines[k].startswith('@@ '))
block = [ln for ln in lines[i + 1:j] if ln.strip() and not ln.startswith('<!--page-->') and not ln.startswith('####')]
text = '\n'.join(block)

# ---------- 2. 锚点定位（顺序查找，保证唯一性） ----------
def find(anchor, start):
    return text.index(anchor, start)

starts = [0]
starts.append(find('မင်း မည်သည် တိုင်းပြည်', starts[-1]))                      # 条2  s2
starts.append(find('မင်းခစား မည်သည်', starts[-1]))                             # 条3  s3
starts.append(find('ပုဏ္ဏား မည်သည်', starts[-1]))                              # 条4  s4
starts.append(find('အိမ်ရှင် မည်သည်', starts[-1]))                             # 条5  s5
starts.append(find('သင်္ကန်းဖိုး မည်သည်', starts[-1]))                         # 条6  s6
starts.append(find('ဤသင်္ကန်းဖိုးဖြင့်ဟူသည်', starts[-1]))                    # 条7  s7
starts.append(find('ဝယ်၍ဟူသည်', starts[-1]))                                   # 条8  s8
starts.append(find('ဖုံးလွှမ်းလော့ဟူသည်', starts[-1]))                        # 条9  s9
starts.append(find('အကယ်၍ ထိုတမန်သည် ထိုရဟန်းသို့', starts[-1]))            # 条10 s10-14
starts.append(find("၊ ထိုတမန်သည် ထိုရဟန်းကို''အသျှင့်အား", starts[-1]))      # 条11 s15-16
starts.append(find('၊ ရဟန်းတို့ သင်္ကန်းကိုအလိုရှိသောရဟန်းသည်', starts[-1]))  # 条12 s17-18
starts.append(find("၊ ''၊ ထိုသူအား", starts[-1]))                               # 条13 s19-20
starts.append(find('အကယ်၍ ထိုတမန်သည် ထိုအမှုကြီးငယ်', starts[-1]))         # 条14 s21-26
starts.append(find('နှစ်ကြိမ်မြောက်လည်း ပြောရမည်။', starts[-1]))             # 条15 s27
starts.append(find('သုံးကြိမ်မြောက်လည်း ပြောရမည်။', starts[-1]))             # 条16 s28
starts.append(find('အကယ်၍ ပြီးစေအံ့', starts[-1]))                            # 条17 s29
starts.append(find('၊ အကယ်၍ မပြီးစေအံ့၊ ထိုအရပ်သို့', starts[-1]))          # 条18 s30
starts.append(find('၊ နေရာ၌ မထိုင်ရ', starts[-1]))                             # 条19 s31
starts.append(find('၊ (ဆွမ်းစသော) အာမိသကို', starts[-1]))                     # 条20 s32
starts.append(find('၊ တရားကို မဟောရ', starts[-1]))                             # 条21 s33
starts.append(find("၊ ''အဘယ်အကြောင်းကြောင့်", starts[-1]))                    # 条22 s34
starts.append(find('၊ အကယ်၍နေရာ၌မူလည်း', starts[-1]))                        # 条23 s35
starts.append(find('နှစ်ကြိမ်မြောက်လည်း ရပ်ရမည်။', starts[-1]))               # 条24 s36
starts.append(find('သုံးကြိမ်မြောက်လည်း ရပ်ရမည်။', starts[-1]))               # 条25 s37
starts.append(find('လေးကြိမ်တောင်း၍ လေးကြိမ်ရပ်ရမည်။', starts[-1]))          # 条26 s38
starts.append(find('ငါးကြိမ်တောင်း၍ နှစ်ကြိမ်ရပ်ရမည်', starts[-1]))           # 条27 s39
starts.append(find('၊ ခြောက်ကြိမ်တောင်းသော် မရပ်ရ။', starts[-1]))            # 条28 s40
starts.append(find('အကယ်၍ ထို့ထက်အလွန်', starts[-1]))                         # 条29 s41
starts.append(find('ရခြင်းကြောင့် စွန့်ခြင်း', starts[-1]))                    # 条30 s42
starts.append(find('သံဃာအားသော်လည်းကောင်း', starts[-1]))                      # 条31 s43
starts.append(find('ရဟန်းတို့ ဤသို့ စွန့်ရမည်။ပ။', starts[-1]))              # 条32 s44
starts.append(find('၊ အကျွန်ုပ်သည်ဤသင်္ကန်းကို', starts[-1]))                 # 条33 s45
starts.append(find('အကယ်၍ မပြီးစေအံ့၊ သင်္ကန်းဖိုး', starts[-1]))            # 条34 s46-48
starts.append(find('ဤသည်ကား ထိုသင်္ကန်းဖိုးပို့စေရာ၌', starts[-1]))           # 条35 s49
starts.append(len(text))

segs = [text[starts[k]:starts[k + 1]] for k in range(len(starts) - 1)]
ns = [1, 1, 1, 1, 1, 1, 1, 1, 1, 5,
      2, 2, 2, 6,
      1, 1, 1, 1, 1, 1, 1, 1, 1,
      1, 1, 1, 1, 1,
      1, 1, 1,
      1, 1,
      3,
      1]

# ---------- 3. 硬性校验 ----------
assert len(segs) == len(ns) == 35
assert sum(ns) == 49, sum(ns)                    # n 之和 = 巴利句总数 (49)
assert ''.join(segs) == text                     # 拼接完全还原原文
assert all(s.strip() for s in segs)              # 无空条目
assert all(starts[k] < starts[k + 1] for k in range(len(starts) - 1))
# 合并不跨段号
groups = {'2122': (1, 1), '2123': (2, 2), '2124': (3, 3), '2125': (4, 4), '2126': (5, 5),
          '2127': (6, 6), '2128': (7, 7), '2129': (8, 8), '2130': (9, 9),
          '2131': (10, 20), '2132': (21, 45), '2133': (46, 48), '2134': (49, 49)}
seg_ranges = [(1, 1), (2, 2), (3, 3), (4, 4), (5, 5), (6, 6), (7, 7), (8, 8), (9, 9), (10, 14),
              (15, 16), (17, 18), (19, 20), (21, 26),
              (27, 27), (28, 28), (29, 29), (30, 30), (31, 31), (32, 32), (33, 33), (34, 34), (35, 35),
              (36, 36), (37, 37), (38, 38), (39, 39), (40, 40),
              (41, 41), (42, 42), (43, 43),
              (44, 44), (45, 45),
              (46, 48),
              (49, 49)]
assert len(seg_ranges) == len(ns)
for (a, b), (n, (r1, r2)) in zip(seg_ranges, zip(ns, seg_ranges)):
    assert n == b - a + 1, (a, b, n)
    assert any(r1 >= lo and r2 <= hi for (lo, hi) in groups.values()), (a, (r1, r2))
# 序号连续且完整覆盖 1..49
covered = sorted(x for (a, b) in seg_ranges for x in range(a, b + 1))
assert covered == list(range(1, 50))

# ---------- 4. 字符统计 ----------
print('len(text)                  =', len(text))
print('len(text.replace(chr(10)," ")) =', len(text.replace('\n', ' ')))
print('len(text) no newline       =', len(text.replace('\n', '')))
print('num segments               =', len(segs))
print('sum(n)                     =', sum(ns))

# ---------- 5. 输出 ----------
for k, (n, s) in enumerate(zip(ns, segs), 1):
    print(f'--- [{k}] n={n} len={len(s)} ---')
    print(s)
    print()

result = {'align': [{'n': ns[k], 'text': segs[k]} for k in range(len(segs))]}
out = json.dumps(result, ensure_ascii=False, separators=(',', ':'))
with open('align_539.json', 'w', encoding='utf-8') as f:
    f.write(out)
print('JSON LENGTH:', len(out))
print(out)
