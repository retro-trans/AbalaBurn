"""Which glyph pixels go missing on screen?  py -3.11 pixstat.py ROW_PART [...]"""
import sys, json, numpy as np
from collections import Counter
import sweepcheck as sc, scene, font
lost = Counter(); tot = Counter(); ex = []
for a in sys.argv[1:]:
    p = sc.OUT/a; info = json.loads((p/'info.json').read_text()); L = {}
    for f in info['scripts']:
        for r in scene.R[f][2:]:
            if len((r.get('en') or '').strip()) > 4: L[r['id']] = r['en']
    done = set()
    for q in sorted(p.glob('*.png'))[::2]:
        fr = sc.frame(q)
        if fr is None: continue
        lit = fr > 225
        for i, t in L.items():
            if i in done: continue
            m = sc.bits(t); s, y, x = sc.find(lit, m)
            if s > .7:
                done.add(i); r = lit[y:y+m.shape[0], x:x+m.shape[1]]; f = font.FONT[font.norm(t)[0]]
                top = min(min(k for k, v in enumerate(font.FONT[c][1][:11]) if v) for c in font.norm(t) if any(font.FONT[c][1][:11])); left = 0
                for yy, xx in np.argwhere(m): tot[(int(xx) % 16, int(yy)+top)] += 1; r[yy, xx] or lost.update([(int(xx) % 16, int(yy)+top, int(xx)//16)])
                if not r[m].all(): ex.append((i, [(int(b), int(a)+top) for a, b in np.argwhere(m & ~r)]))
    print(a, len(done), '/', len(L), 'lines located')
print('lost (x mod 16, row, tile):', lost.most_common(30)); print(ex[:20])
