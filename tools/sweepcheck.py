"""Match captured cutscene frames against the script, pixel by pixel.  py -3.11 sweepcheck.py [ROW_PART ...]
Every script line is drawn with the patch font and searched for in the frames; a line counts as seen when
its pixels are lit and the pixels of its drop shadow are dark.  Writes work/source/sweepcheck.json."""
import json, os, sys
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')          # one thread per worker process
from multiprocessing import Pool
from pathlib import Path
import numpy as np
from PIL import Image
from disc import ROOT
import font
PASS = .985                        # one wrong letter in a line scores below this
OUT = ROOT/'work/emulator/duckstation/captures/sweep'
def bits(s):
    a = np.zeros((11, font.width(s)+8), bool); x = 0
    for c in font.norm(s):
        adv, rows, w = font.FONT[c]
        for y, v in enumerate(rows[:11]):
            for k in range(8):
                if v >> (7-k) & 1: a[y, x+k] = 1
        x += adv
    ys, xs = np.nonzero(a); return a[ys.min():ys.max()+1, xs.min():xs.max()+1]
def stretch(H=224, N=240):
    m = np.zeros((N, H))
    for y in range(N):
        c = (y+.5)*H/N-.5; i = int(np.floor(c))
        for k, w in ((i, 1-c+i), (i+1, c-i)): m[y, min(max(k, 0), H-1)] += w
    return np.linalg.pinv(m)
UN = stretch()                   # the emulator stretches 224 lines to 240; this undoes it exactly
UN32 = UN.astype('f4'); UN480 = stretch(224, 480).astype('f4')
def frame(q):
    """darker of brightness and blue, in the game's own 224 lines: text is white, bright sand and gold are not"""
    im = Image.open(q).convert('RGB')
    b = np.asarray(im.getchannel(2)); m = b.max()
    if im.size == (640, 480):                                # opening roll: text columns are doubled, both halves must be lit
        a = np.minimum(UN480@np.asarray(im.convert('L')).astype('f4'), UN480@b.astype('f4')); 
        p = np.minimum(a[:, ::2], a[:, 1::2]); q = np.zeros_like(p); q[:, :-1] = np.minimum(a[:, 1:-1:2], a[:, 2::2]); return max(p, q, key=lambda z: (z > 225).sum())
    if im.size != (320, 240): return None
    if m < 200: return np.zeros((224, 320), 'f4')            # black or faded frame: no text
    return np.minimum(UN32@np.asarray(im.convert('L')).astype('f4'), UN32@b.astype('f4'))
def mask(lit): return int.from_bytes(np.packbits(lit, bitorder='little').tobytes(), 'little')
def shape(m):
    """(text, shadow only) pixels: the game paints every glyph again in black one pixel right and down"""
    h, w = m.shape; t = np.zeros((h+1, w+1), bool); t[:h, :w] = m; d = np.zeros_like(t); d[1:, 1:] = m; return t, d & ~t
def picks(t, W=320):
    ys, xs = np.nonzero(t); return [int(ys[i]*W+xs[i]) for i in np.linspace(0, len(ys)-1, min(len(ys), 24)).astype(int)]
def find(lit, m, big=None, W=320):
    """best (score, y, x): share of text pixels lit minus share of shadow pixels lit.
    Candidates: of 24 text and 24 shadow test pixels, each split in 3 groups, one group of each must be right."""
    t, d = m if isinstance(m, tuple) else shape(m)
    if t.shape[1] >= W: return 0, 0, 0
    big = mask(lit) if big is None else big
    g = [-1]*3; k = [0]*3
    for i, o in enumerate(picks(t)): g[i % 3] &= big >> o
    c = g[0] | g[1] | g[2]
    if not c: return 0, 0, 0
    for i, o in enumerate(picks(d)): k[i % 3] |= big >> o
    c &= ~(k[0] & k[1] & k[2])
    if not c: return 0, 0, 0
    pos = np.nonzero(np.unpackbits(np.frombuffer(c.to_bytes((c.bit_length()+7)//8, 'little'), 'u1'), bitorder='little'))[0]
    h, w = t.shape; best = (0, 0, 0)
    for y, x in zip(pos//W, pos % W):
        if y+h > lit.shape[0] or x+w > W: continue
        r = lit[y:y+h, x:x+w]; s = r[t].mean()-r[d].mean()
        if s > best[0]: best = (float(s), int(y), int(x))
    return best
def scene(p):
    p = Path(p); info = json.loads((p/'info.json').read_text()); import scene as sc
    ids = info['scripts']; lines = {}
    for f in ids:
        for r in sc.R[f][2:]:
            if len((r.get('en') or '').strip()) >= 2: lines[r['id']] = shape(bits(r['en']))
    seen = {}
    for q in sorted(p.glob('*.png')):
        a = frame(q)
        if a is None: continue
        lit = a > 225; big = mask(lit)
        if not big: continue
        for i, m in lines.items():
            if seen.get(i, (0,))[0] >= .999: continue
            s = find(lit, m, big)
            if s[0] > seen.get(i, (0,))[0]: seen[i] = (*s, q.name)
    return p.name, ids, len(lines), {i: seen.get(i, (0, 0, 0, '')) for i in lines}
if __name__ == '__main__':
    ps = [OUT/a for a in sys.argv[1:]] or sorted(p.parent for p in OUT.glob('*/info.json')); tot = {}
    with Pool(9) as pool:
        for name, ids, n, seen in pool.imap_unordered(scene, sorted(ps, key=lambda p: -len(list(p.glob('*.png'))))):
            miss = [i for i, s in seen.items() if s[0] < PASS]; tot[name] = dict(scripts=ids, lines=n, seen=seen)
            print(name, ids, f'{n-len(miss)}/{n}', 'missing:', miss[:12], flush=True)
    f = ROOT/'work/source/sweepcheck.json'; tot = {**(json.loads(f.read_text()) if f.exists() and sys.argv[1:] else {}), **tot}; f.write_text(json.dumps(tot))
