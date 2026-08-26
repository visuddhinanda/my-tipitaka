# -*- coding: utf-8 -*-
import json, io

with io.open('align_orig.txt', encoding='utf-8') as f:
    text = f.read()

assert text.endswith('။'), repr(text[-30:])

def cut_after(marker, include_newline=True):
    idx = text.find(marker)
    assert idx != -1, 'marker not found: %r' % marker
    end = idx + len(marker)
    if include_newline and end < len(text) and text[end] == '\n':
        end += 1
    return end

c1  = cut_after('(မိန့်တော်မူ၏)။')
c2  = cut_after('အသုဘသမာပတ်၏ ဂုဏ်ကို ဟောတော်မူပါသည်။')
c3  = cut_after('အသျှင်ဘုရား ထိုရဟန်းတို့သည်', include_newline=False)
c4  = cut_after('နေကြပါကုန်သည်၊')
c5  = cut_after('ရှက်နိုးစက်ဆုပ်ကြပါကုန်သည်၊')
c6  = cut_after('ပြောဆိုကြပါသည်။')
c7  = cut_after('ခြောက်ဆယ်တို့ကိုလည်း တစ်ရက်တည်းဖြင့် သတ်ပါသည်။')
c8  = cut_after('ဟု လျှောက်၏၊')
c9  = cut_after('ဟု မိန့်တော်မူရာ')
c10 = cut_after('မြတ်စွာဘုရားထံ ချဉ်းကပ်၍', include_newline=False)

cuts = [c1, c2, c3, c4, c5, c6, c7, c8, c9, c10]
ns = [2, 1, 1, 1, 1, 3, 1, 1, 1, 1, 3]

segs = []
prev = 0
for c in cuts:
    assert prev < c, (prev, c)
    segs.append(text[prev:c])
    prev = c
segs.append(text[prev:])

joined = ''.join(segs)
assert joined == text, 'CONCAT MISMATCH'
assert sum(ns) == 16, sum(ns)
for s in segs:
    assert s.strip() != '', 'empty segment'

print('total chars (incl newlines):', len(text))
print('chars without newlines:', len(text.replace('\n', '')))
print('chars without any whitespace:', len(''.join(text.split())))

for m in ['အသုဘကမ္မဋ္ဌာန်းစီးဖြန်းပွားများခြင်း၏', 'အသုဘ့တရားစကား',
          'သတ်ခအဖြစ်ဖြင့်ရသည်ဖြစ်၍', '။ပ။', "'ဇီဝိတိန္ဒြေ'",
          'မြတ်စွာဘုရားအား-', 'ယခုအခါ၌ကြွရန်', 'မိန့်တော်မူရာအသျှင်အာနန္ဒာသည်',
          'ဝေသာလီမြို့ကိုအမှီပြု၍', 'အသုဘက']:
    assert text.count(m) >= 1, 'missing: %r' % m

for i, (n, s) in enumerate(zip(ns, segs), 1):
    print('--- seg %d (n=%d, len=%d) ---' % (i, n, len(s)))
    print(s)
    print()

i4 = segs[3].find('အသုဘက')
print('context after အသုဘက in seg4:', segs[3][i4:i4 + 14])

out = {'align': [{'n': n, 'text': s} for n, s in zip(ns, segs)]}
with io.open('align_out.json', 'w', encoding='utf-8') as f:
    f.write(json.dumps(out, ensure_ascii=False))
print('JSON written ok')
