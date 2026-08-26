# -*- coding: utf-8 -*-
# Build final alignment JSON for cs_para 73 (Pali [160]-[168]) from the
# ground-truth original text, and verify under the checker's normalizations.
import json, os, sys

BASE = os.path.dirname(os.path.abspath(__file__))
os.chdir(os.path.join(BASE, '_align_check'))

# Load the candidate fragments (already reconstructed from original.txt).
ns = {}
src = open('check.py', encoding='utf-8').read()
exec(compile(src, 'check.py', 'exec'), ns)
frags = ns['frags']

orig = open('original.txt', encoding='utf-8').read().rstrip('\n')
joined = ''.join(f['text'] for f in frags)
orig_norm = orig.replace('\n', ' ')     # newlines as spaces
s_orig = ''.join(orig.split())          # strip all whitespace
s_join = ''.join(joined.split())

problems = []
def chk(cond, msg):
    print(('PASS ' if cond else 'FAIL ') + msg)
    if not cond:
        problems.append(msg)

chk(sum(f['n'] for f in frags) == 29, 'sum(n) == 29 (got %d)' % sum(f['n'] for f in frags))
chk(len(frags) >= 1, 'at least 1 fragment (got %d)' % len(frags))
chk(all(f['text'].strip() != '' for f in frags), 'every fragment non-empty')
chk(all('\n' not in f['text'] for f in frags), 'no fragment contains a newline')
chk(orig_norm == joined, 'joined == original with newlines->spaces')
chk(len(orig_norm) == len(joined), 'equal length under newlines->spaces (%d)' % len(orig_norm))
chk(s_orig == s_join, 'whitespace-stripped equality')
chk(len(s_orig) == 2310 and len(s_join) == 2310, 'stripped length == 2310 (orig %d / join %d)' % (len(s_orig), len(s_join)))

# Show where the kukkucca spellings land in the joined text vs original
for label, t in (('orig', orig_norm), ('join', joined)):
    print(label, 'kukkucca forms:')
    i = 0
    while True:
        i = t.find('သံသယ', i)
        if i < 0:
            break
        print('   ', repr(t[i:i+22]))
        i += 1

if problems:
    sys.exit(1)

out = json.dumps({'align': [{'n': f['n'], 'text': f['text']} for f in frags]},
                 ensure_ascii=False)
with open(os.path.join(BASE, '_align_73_final.json'), 'w', encoding='utf-8') as fh:
    fh.write(out)
print('\nJSON written, bytes:', len(out.encode('utf-8')))
print(out)
