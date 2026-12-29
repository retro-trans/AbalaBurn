"""Print scripts for the editorial pass, source beside translation.  py -3.11 review.py FIRST LAST
(output contains source text: read it, never save it into a tracked folder)"""
import json, sys
R = json.load(open('../work/translation/en/script.json', encoding='utf-8')); a, b = int(sys.argv[1]), int(sys.argv[2]); seen = set(); S = {}
for r in R: S.setdefault(int(r['id'][:4]), []).append(r)
for f, rs in S.items():
    k = tuple(r['jp'] for r in rs[2:]); dup = k in seen; seen.add(k)
    if dup or f == 21 or not a <= f <= b: continue
    print(f'## {f}')
    for i, r in enumerate(rs[2:], 2):
        if r['jp'].strip('\u3000 '): print(i, r['jp'].replace('\u3000', ' ').strip(), '|', r.get('en'))
