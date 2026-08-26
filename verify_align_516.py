import json

with open('burmese_original.txt', 'r', encoding='utf-8', newline='') as f:
    orig = f.read()

with open('alignment.json', 'r', encoding='utf-8') as f:
    data = json.load(f)

align = data['align']
texts = [a['text'] for a in align]
joined = ''.join(texts)

print('num segments:', len(align))
print('sum n:', sum(a['n'] for a in align), '(expected 25)')
print('orig length:', len(orig))
print('joined length:', len(joined))

if joined == orig:
    print('EXACT MATCH: concatenation equals original')
else:
    print('MISMATCH!')
    for i, (c1, c2) in enumerate(zip(joined, orig)):
        if c1 != c2:
            print('first diff at index', i)
            print('joined:', repr(joined[max(0, i-20):i+20]))
            print('orig  :', repr(orig[max(0, i-20):i+20]))
            break
    if len(joined) != len(orig):
        print('length differs')
    raise SystemExit(1)

# check no empty text
for a in align:
    if a['text'] == '':
        print('EMPTY SEGMENT at', a)
        raise SystemExit(1)

# check no cross-paragraph merge: each segment's text should not span two paragraphs
# (i.e., it should not contain a newline that is not part of the paragraph text...)
print('segments with newline inside:', [i for i, a in enumerate(align) if '\n' in a['text']])
print('RESULT: OK')
