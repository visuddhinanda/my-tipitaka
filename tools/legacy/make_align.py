import os
#!/usr/bin/env python3
"""按「块 + 锚点」把缅译切给巴利句，切片一律从源文本取，绝不手打。

对齐规格（align spec）长这样：

    {"cs_para": 1,
     "sids": ["213-5-2-22", ...],          # 顺序即句序
     "plan": [ [0, "…尾部锚点…"],           # 从当前游标切到锚点末尾
               [0, None],                   # 切到该块结尾
               ["merge", 1, 9],             # 把第 1..9 块整体并给这一句
               ["empty"] ]}                 # 空句

plan 与 sids 一一对应。游标只会前进，所以语序天然无法被打乱。
"""
import io
import sys
import json

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from html2md import parse_md  # noqa: E402


def load_blocks(md_path, cs):
    blocks = parse_md(io.open(md_path, encoding='utf-8').read())
    return [t for k, t, c in blocks
            if c == cs and k not in ('page', 'h1', 'h2', 'h3', 'h4')]


def build(md_path, spec):
    blocks = load_blocks(md_path, spec['cs_para'])
    bi, pos = 0, 0          # 当前块索引、块内游标
    out = []
    for sid, step in zip(spec['sids'], spec['plan']):
        if step[0] == 'empty':
            out.append({'sid': sid, 'text': ''})
            continue
        if step[0] == 'merge':
            lo, hi = step[1], step[2]
            assert bi == lo and pos == 0, f'merge 起点对不上: {bi},{pos} vs {lo}'
            txt = '\n'.join(blocks[lo:hi + 1])
            bi, pos = hi + 1, 0
            out.append({'sid': sid, 'text': txt})
            continue
        idx, anchor = step
        assert idx == bi, f'块索引对不上: 期待 {bi}，规格写 {idx}'
        if anchor is None:
            txt = blocks[bi][pos:]
            bi, pos = bi + 1, 0
        else:
            j = blocks[bi].find(anchor, pos)
            assert j >= 0, f'块 {bi} 里找不到锚点 {anchor!r}'
            end = j + len(anchor)
            txt = blocks[bi][pos:end]
            pos = end
            if pos >= len(blocks[bi]):
                bi, pos = bi + 1, 0
        out.append({'sid': sid, 'text': txt.strip()})
    assert bi >= len(blocks), f'还有 {len(blocks) - bi} 块没分配'
    return {'cs_para': spec['cs_para'], 'sentences': out}


if __name__ == '__main__':
    md_path, spec_path, out_path = sys.argv[1], sys.argv[2], sys.argv[3]
    spec = json.load(open(spec_path))
    res = build(md_path, spec)
    json.dump(res, open(out_path, 'w'), ensure_ascii=False, indent=1)
    print(f'{out_path}: {len(res["sentences"])} 句，'
          f'空句 {sum(1 for s in res["sentences"] if not s["text"])}')
