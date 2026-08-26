# -*- coding: utf-8 -*-
import json, sys

with open('bur_tmp_1613.txt', encoding='utf-8') as f:
    raw = f.read()

blocks = [b for b in raw.split('\n') if b.strip() != '']
text = ' '.join(blocks)

# sanity counts
assert text.startswith('၃၈၂။'), 'must start with section number'
assert text.endswith('ပြန်ကြွ၏။'), 'must end with final verb'
assert text.count('ခင်းပေးလော့၊') == 10, 'expect 10 comma-terminated list items'
assert text.count('ခင်းပေးလော့') == 12, 'expect 10 comma + 2 quote-terminated (16 & 30)'
assert text.count('ခင်းပေး၏၊') == 1, 'expect one comma form'
assert text.count('ခင်းပေး၏။') == 7, 'expect 7 period forms'

# (n, anchor-that-ENDS-the-segment)
spec = [
    (1, 'ခင်းပေး၏၊'),                                   # 1
    (2, 'ခင်းပေး၏။'),                                   # 2-3
    (2, 'ခင်းပေး၏။'),                                   # 4-5
    (2, 'ခင်းပေး၏။'),                                   # 6-7
    (2, 'ခင်းပေး၏။'),                                   # 8-9
    (2, 'ခင်းပေး၏။'),                                   # 10-11
    (1, 'ခင်းပေး၏။'),                                   # 12
    (2, 'လာကုန်၏၊'),                                    # 13-14
    (2, 'ဆိုကုန်၏။'),                                    # 15-16
    (2, 'ဆို၏၊'),                                        # 17-18
    (1, 'ညွှန်းကုန်၏၊'),                                 # 19
    (1, 'ခင်းပေးလော့၊'),                                 # 20
    (1, 'ခင်းပေးလော့၊'),                                 # 21
    (1, 'ခင်းပေးလော့၊'),                                 # 22
    (1, 'ခင်းပေးလော့၊'),                                 # 23
    (1, 'ခင်းပေးလော့၊'),                                 # 24
    (1, 'ခင်းပေးလော့၊'),                                 # 25
    (1, 'ခင်းပေးလော့၊'),                                 # 26
    (1, 'ခင်းပေးလော့၊'),                                 # 27
    (1, 'ခင်းပေးလော့၊'),                                 # 28
    (1, 'ခင်းပေးလော့၊'),                                 # 29
    (1, "ခင်းပေးလော့''ဟု (အဝေး၌ ညွှန်းကုန်၏)။"),     # 30
    (1, 'သွား၏။'),                                       # 31
    (1, 'လိုက်ကုန်၏၊'),                                  # 32
    (2, 'အိပ်ရာ နေရာကို ခင်းပေး၏။'),                  # 33-34
    (1, 'ပြန်ကြွ၏။'),                                    # 35
]

pos = 0
out = []
for i, (n, anchor) in enumerate(spec, 1):
    idx = text.find(anchor, pos)
    if idx == -1:
        print(f'ANCHOR {i} NOT FOUND after pos {pos}: {anchor!r}', file=sys.stderr)
        sys.exit(1)
    e = idx + len(anchor)
    # attach one following space (representing the inter-block newline or post-punct space) to this segment's end
    if e < len(text) and text[e] == ' ':
        e += 1
    seg = text[pos:e]
    assert seg.strip() != '', f'empty segment {i}'
    out.append({'n': n, 'text': seg})
    pos = e

if pos != len(text):
    print('REMAINING:', repr(text[pos:]), file=sys.stderr)
    sys.exit(1)

total = sum(o['n'] for o in out)
print('segments:', len(out), 'total n:', total, file=sys.stderr)
assert total == 35, 'n must sum to 35'
assert ''.join(o['text'] for o in out) == text, 'concatenation mismatch'

with open('align_1613.json', 'w', encoding='utf-8') as f:
    json.dump({'align': out}, f, ensure_ascii=False)

print(json.dumps({'align': out}, ensure_ascii=False))
