"""Opening roll check: every lit run must be an even number of pixels wide (columns are doubled).  py -3.11 oddruns.py
Only looks inside the lines that sweepcheck.find locates, so logos and the floor picture do not count."""
import numpy as np, sweepcheck as sc, scene, sys
from PIL import Image
if __name__ == '__main__':
    L = [sc.shape(sc.bits(r['en'])) for r in scene.R[20][2:] if len((r.get('en') or '').strip()) >= 6]; n = odd = lines = 0; ex = []
    fs = [f for f in sorted((sc.OUT/'9_00').glob('*.png')) if Image.open(f).size == (640, 480)][::6]
    for f in fs:
        im = Image.open(f).convert('RGB'); b = sc.UN480@np.asarray(im.getchannel(2)).astype('f4'); lit = sc.frame(f) > 225; big = sc.mask(lit)
        for m in L:
            s, y, x = sc.find(lit, m, big)
            if s < .9: continue
            lines += 1
            for v in range(y, y+m[0].shape[0]-1):       # 24 px beyond both ends, so strays after a line count
                a, e = max(0, 2*x-24), min(640, 2*x+2*m[0].shape[1]+24)
                r = np.concatenate([[0], (b[v, a:e] > 235).astype(int), [0]]); d = np.nonzero(np.diff(r))[0]; w = d[1::2]-d[::2]; n += len(w); k = int((w % 2).sum()); odd += k
                if k and len(ex) < 6: ex.append((f.stem, v, (d[::2][w % 2 == 1]+a).tolist()[:4]))
    print('frames', len(fs), 'lines', lines, 'lit runs', n, 'odd width', odd, ex)
