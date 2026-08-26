import os
#!/usr/bin/env python3
"""按 cs_para 取一段的「巴利句 + 缅译块」，供 LLM 逐句对齐。

    python3 tools/segment.py <md 文件> <wikipali paras json> <cs_para> [...]

巴利句现抓现用，不预抓全书。
"""
import re
import io
import sys
import json
import subprocess

WP = "/mnt/visuddhinanda/.claude/plugins/cache/wikipali/wikipali/0.8.7/bin/wikipali"

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from html2md import parse_md  # noqa: E402


def mm_blocks(md_path, cs):
    blocks = parse_md(io.open(md_path, encoding='utf-8').read())
    return [(k, t) for k, t, c in blocks if c == cs and k not in ('page',)]


def wp_paras(paras_json, book, cs):
    d = json.load(open(paras_json))
    return [x['paragraph'] for x in d
            if x.get('cs_para') == cs and x['book'] == book]


def fetch_pali(book, paras):
    coords = [f'{book}:{p}' for p in paras]
    r = subprocess.run([WP, 'get', *coords, '--json', '--limit', '5000'],
                       capture_output=True, text=True)
    out = []
    for x in json.loads(r.stdout):
        txt = re.sub(r'<[^>]+>', '', x['content']).strip()
        out.append({
            'sid': f"{x['book']}-{x['paragraph']}-{x['word_start']}-{x['word_end']}",
            'para': x['paragraph'],
            'text': txt,
        })
    return out


def main():
    md_path, paras_json = sys.argv[1], sys.argv[2]
    book = int(json.load(open(paras_json))[0]['book'])
    for cs in [int(x) for x in sys.argv[3:]]:
        paras = wp_paras(paras_json, book, cs)
        pali = fetch_pali(book, paras)
        mm = mm_blocks(md_path, cs)
        print(f'\n===== cs_para {cs} =====')
        print(f'--- 巴利 {len(pali)} 句（wp 段 {paras}）---')
        for i, s in enumerate(pali):
            print(f'P{i:03d} [{s["sid"]}] {s["text"]}')
        print(f'--- 缅译 {len(mm)} 块 ---')
        for i, (k, t) in enumerate(mm):
            print(f'M{i:03d} <{k}> {t}')


if __name__ == '__main__':
    main()
