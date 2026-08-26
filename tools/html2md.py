#!/usr/bin/env python3
"""缅译三藏 HTML → 对齐用 markdown。

设计目标只有一个：**零丢字**。
转换后 verify_md() 把 markdown 解析回块序列，与 HTML 解析出的块序列逐字比对，
不等就报错。段号只修「破坏单调性」的排印错，其余一律原样保留。

markdown 格式
    @@ <cs_para>      段落边界（对应 wikipali 的 cs_para）
    # / ## / ### / #### <text>    原 h1-h4 标题
    <!--page-->       原 HTML 里的 `--` 分页符
    > <text>          原 <p class="footnote">
    <text>            其余正文块，一块一行

正文块内部不做任何改写：不去空格、不换标点、不动缅文数字。
"""
import re
import io
import sys
import json
import pathlib

MY = "၀၁၂၃၄၅၆၇၈၉"

# 块级元素。源文件里标题标签有两类畸形，都得容忍，否则正则会跨块吞字：
#   1. `</h4p>` 多一个 p（01_vinaya_01 有一处）
#   2. `<h4>…</h3>` / `<h3>…</h4>` 开闭层级交叉错配（开闭总数仍相等，
#      所以不能靠计数发现）。因此标题的闭合标签不要求同名，任一 h1-h4
#      闭合即可，层级以**开标签**为准（那才是实际渲染出的层级）。
BLOCK_RE = re.compile(r'<p\b[^>]*class="([^"]*)"[^>]*>(.*?)</p>'
                      r'|<(h[1-4])\b[^>]*>(.*?)</h[1-4]p?>', re.S)
PARA_SPAN_RE = re.compile(r'<span class="paragraph">([^<]*)</span>')
LEVEL = {'h1': 1, 'h2': 2, 'h3': 3, 'h4': 4}


def my2int(s):
    s = s.strip()
    if s and all(c in MY for c in s):
        return int(''.join(str(MY.index(c)) for c in s))
    return None


def strip_tags(t):
    return re.sub(r'<[^>]+>', '', t)


def esc(t):
    """markdown 是行式的，块内换行必须转义，否则一块会被读成多块。"""
    return t.replace('\\', '\\\\').replace('\n', '\\n')


def unesc(t):
    return re.sub(r'\\(\\|n)', lambda m: '\\' if m.group(1) == '\\' else '\n', t)


def parse_html(path):
    """HTML → [(kind, text, cs_para)]，kind ∈ h1..h4 / page / footnote / text。

    cs_para 为该块所属的段号；书首标题区（第一个段标之前）为 None。
    """
    s = io.open(path, encoding='utf-8').read()
    body = s[s.find('<body>') + 6:s.rfind('</body>')]

    # 先把块级元素与裸的 `--` 分页符按出现顺序切出来
    events = []
    for m in BLOCK_RE.finditer(body):
        if m.group(3):
            tag, cls, inner = m.group(3), '', m.group(4)
        else:
            tag, cls, inner = 'p', m.group(1), m.group(2)
        events.append((m.start(), tag, cls, inner))
    for m in re.finditer(r'^--$', body, re.M):
        events.append((m.start(), 'page', '', ''))
    events.sort(key=lambda e: e[0])

    blocks = []
    cur = None      # 当前 cs_para
    seq = []        # 已见段号，用于只修破坏单调性的点
    fixes = []
    for _, tag, cls, inner in events:
        if tag == 'page':
            blocks.append(('page', '', cur))
            continue
        if tag in LEVEL:
            blocks.append((tag, strip_tags(inner), cur))
            continue
        # <p>
        sp = PARA_SPAN_RE.search(inner)
        if sp:
            n = my2int(sp.group(1))
            if seq and (n is None or n <= seq[-1]):
                fixes.append((len(seq) + 1, sp.group(1), seq[-1] + 1))
                n = seq[-1] + 1
            seq.append(n)
            cur = n
        kind = 'footnote' if cls == 'footnote' else 'text'
        blocks.append((kind, strip_tags(inner), cur))
    return blocks, seq, fixes


def to_md(blocks, meta):
    out = ['---']
    for k, v in meta.items():
        out.append(f'{k}: {v}')
    out.append('---')
    cur = None
    for kind, text, cs in blocks:
        if cs != cur and cs is not None:
            out.append('')
            out.append(f'@@ {cs}')
            cur = cs
        if kind == 'page':
            out.append('<!--page-->')
        elif kind in LEVEL:
            out.append('')
            out.append('#' * LEVEL[kind] + ' ' + esc(text))
            out.append('')
        elif kind == 'footnote':
            out.append('> ' + esc(text))
        else:
            out.append(esc(text) if text else '<!--empty-->')
    return '\n'.join(out) + '\n'


def parse_md(md):
    """markdown → [(kind, text, cs_para)]，必须与 parse_html 的输出等价。"""
    body = md.split('---\n', 2)[-1]
    blocks = []
    cur = None
    for line in body.split('\n'):
        if not line:
            continue
        if line.startswith('@@ '):
            cur = int(line[3:])
            continue
        if line == '<!--page-->':
            blocks.append(('page', '', cur))
        elif line == '<!--empty-->':
            blocks.append(('text', '', cur))
        elif line.startswith('> '):
            blocks.append(('footnote', unesc(line[2:]), cur))
        elif re.match(r'^#{1,4} ', line):
            h = len(line) - len(line.lstrip('#'))
            blocks.append((f'h{h}', unesc(line[h + 1:]), cur))
        else:
            blocks.append(('text', unesc(line), cur))
    return blocks


def verify(blocks, md):
    """零丢字校验：markdown 解析回来必须与 HTML 解析结果完全一致。"""
    back = parse_md(md)
    if len(back) != len(blocks):
        return False, f'块数不等: html {len(blocks)} vs md {len(back)}'
    for i, (a, b) in enumerate(zip(blocks, back)):
        if a != b:
            return False, f'第 {i} 块不等:\n  html={a!r}\n  md  ={b!r}'
    src = ''.join(t for _, t, _ in blocks)
    dst = ''.join(t for _, t, _ in back)
    if src != dst:
        return False, '字符流不等'
    return True, f'{len(blocks)} 块 / {len(src)} 字 全等'


def convert(html_path, out_path, pali_book=None):
    blocks, seq, fixes = parse_html(html_path)
    cs = sorted({c for _, _, c in blocks if c})
    meta = {
        'source': pathlib.Path(html_path).name,
        'pali_book': pali_book if pali_book is not None else '',
        'cs_para_count': len(cs),
        'cs_para_range': f'{cs[0]}-{cs[-1]}' if cs else '',
        'blocks': len(blocks),
    }
    md = to_md(blocks, meta)
    ok, msg = verify(blocks, md)
    if not ok:
        raise SystemExit(f'✗ {html_path}: 校验失败 {msg}')
    pathlib.Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    io.open(out_path, 'w', encoding='utf-8').write(md)
    contiguous = seq == list(range(1, len(seq) + 1))
    return dict(out=out_path, blocks=len(blocks), cs=len(cs),
                contiguous=contiguous, fixes=fixes, verify=msg)


if __name__ == '__main__':
    src, dst = sys.argv[1], sys.argv[2]
    pb = sys.argv[3] if len(sys.argv) > 3 else None
    r = convert(src, dst, pb)
    print(json.dumps(r, ensure_ascii=False, indent=1))
