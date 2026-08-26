import os
#!/usr/bin/env python3
"""对齐结果的字符级校验。

规则（用户定的硬约束）：
  1. 绝对不能丢字
  2. 绝对不能调换语序
  3. 可以有空句
  4. 对不上的译文可以并入相邻句

前三条等价于一个可机械判定的条件：
    对齐后各句译文按句序拼接，去掉所有空白字符后，
    必须与该段缅译原文去掉空白后**逐字符完全相同**。

丢字 → 长度变短；换序 → 字符序列不同；并句/空句 → 不影响拼接结果。
所以这一个断言就把三条全覆盖了。

用法：
    python3 tools/verify_align.py <md 文件> <对齐 json>

对齐 json 格式：
    {"cs_para": 332,
     "sentences": [{"sid": "213-1414-2-9", "text": "…"}, …]}
    text 为空字符串表示空句。
"""
import re
import io
import sys
import json

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from html2md import parse_md  # noqa: E402

WS = re.compile(r'\s+')


def nows(s):
    return WS.sub('', s)


def source_text(md_path, cs):
    blocks = parse_md(io.open(md_path, encoding='utf-8').read())
    return ''.join(t for k, t, c in blocks
                   if c == cs and k not in ('page', 'h1', 'h2', 'h3', 'h4'))


def check(md_path, align_path):
    a = json.load(open(align_path))
    cs = a['cs_para']
    src = nows(source_text(md_path, cs))
    got = nows(''.join(s['text'] for s in a['sentences']))
    n_empty = sum(1 for s in a['sentences'] if not s['text'].strip())

    ok = src == got
    print(f'cs_para {cs}')
    print(f'  句数      {len(a["sentences"])}（空句 {n_empty}）')
    print(f'  原文字符  {len(src)}')
    print(f'  对齐后    {len(got)}')
    if ok:
        print('  ✓ 逐字符完全相同——未丢字、未换序')
        return True
    # 定位第一个差异，方便修
    for i, (x, y) in enumerate(zip(src, got)):
        if x != y:
            print(f'  ✗ 首个差异在第 {i} 字')
            print(f'    原文 …{src[max(0,i-25):i+25]}…')
            print(f'    对齐 …{got[max(0,i-25):i+25]}…')
            break
    else:
        d = len(src) - len(got)
        end = min(len(src), len(got))
        if d > 0:
            print(f'  ✗ 对齐结果少了 {d} 字，尾部缺：…{src[end:end+60]}')
        else:
            print(f'  ✗ 对齐结果多了 {-d} 字，多出：…{got[end:end+60]}')
    return False


if __name__ == '__main__':
    sys.exit(0 if check(sys.argv[1], sys.argv[2]) else 1)
