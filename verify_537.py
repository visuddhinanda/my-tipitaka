# -*- coding: utf-8 -*-
"""独立校验：模拟校验方逻辑，对 align_537.json 做逐字比对。"""
import json, re

# 重新从 md 提取原文（与生成脚本同一来源）
with open('md/01_vinaya_01.md', encoding='utf-8') as f:
    lines = f.read().split('\n')
i = lines.index('@@ 537')
j = next(k for k in range(i + 1, len(lines)) if lines[k].startswith('@@ '))
block = [ln for ln in lines[i + 1:j] if ln.strip() and not ln.startswith('<!--page-->') and not ln.startswith('####')]
orig = '\n'.join(block)

data = json.load(open('align_537.json', encoding='utf-8'))
segs = [e['text'] for e in data['align']]
ns = [e['n'] for e in data['align']]

def norm_nl(s):   # 换行 → 空格（题目第 5 条）
    return s.replace('\n', ' ')
def norm_all(s):  # 去掉全部空白
    return re.sub(r'\s', '', s)

cat = ''.join(segs)

print('== 校验 1：n 之和 ==', sum(ns), '(应为 55)')
print('== 校验 2：无空条目 ==', all(e['text'].strip() for e in data['align']))
print('== 校验 3：精确拼接 ==', cat == orig)
print('== 校验 4：换行→空格后拼接 ==', norm_nl(cat) == norm_nl(orig))
print('== 校验 5：去掉空白后拼接 ==', norm_all(cat) == norm_all(orig))
print('== 校验 6：去掉空白后的字符数 ==', len(norm_all(cat)), '(校验方报告 4053)')

# 定位差异（若校验 3 失败）
if cat != orig:
    for k in range(min(len(cat), len(orig))):
        if cat[k] != orig[k]:
            print('首个差异在位置', k)
            print('原文:', repr(orig[max(0,k-10):k+10]))
            print('对齐:', repr(cat[max(0,k-10):k+10]))
            break
    else:
        print('长度不同:', len(cat), len(orig))

# 重点复查上次出错的位置：ဆိုအပ်လျက် အဘယ့်ကြောင့်
seg26 = data['align'][25]['text']
assert "ဆိုအပ်လျက် အဘယ့်ကြောင့်" in seg26, seg26
print('== 校验 7：第26条 含“ဆိုအပ်လျက် အဘယ့်ကြောင့်”（无多余 ့）== OK')
# 全文中 “့” 只应出现在合法位置：统计 vs 原文
print('== 校验 8：全文 ့ 计数 ==', norm_all(cat).count('့'), norm_all(orig).count('့'))
