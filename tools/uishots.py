"""Labelled UI screenshots with coordinates.  py -3.11 uishots.py
Takes the newest playtest gallery, finds every translated menu string on each screen with the patch font, and writes
work/ui/NAME.png (boxes with record ids) and work/ui/ui.json (id, text, x, y, width, height in game pixels)."""
import json, re, shutil
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageDraw
from disc import ROOT
import build, sweepcheck as sc
UI = ROOT/'work/ui'; MARK = .985
def lit(im):
    """(lit pixels in 320x224, horizontal scale): text here can be any colour, so take the brightest channel"""
    m = np.asarray(im.convert('RGB')).max(2).astype('f4')
    if im.size == (640, 480):
        a = sc.UN480@m; p = np.minimum(a[:, ::2], a[:, 1::2]); q = np.zeros_like(p); q[:, :-1] = np.minimum(a[:, 1:-1:2], a[:, 2::2]); return [(p > t, 2, 0) for t in (105, 190)] + [(q > t, 2, 1) for t in (105, 190)]
    return [(sc.UN32@m > t, 1, 0) for t in (105, 190)] if im.size == (320, 240) else []
def strings():
    for n in ('exe', 'overlay'):
        for r in build.load(n+'.json'):
            t = r.get('en') or ''
            for k, s in enumerate(re.split('[\0-\x1f]+', t)):
                if len(re.sub('[^A-Za-z0-9]', '', s)) >= 2 and all(ord(c) < 127 for c in s): yield r['id'], s.strip()
def one(a):
    r, src = a; im = Image.open(src).convert('RGB'); out = []
    for L, k, o in lit(im):
        big = sc.mask(L)
        for i, s in strings():
            t = sc.shape(sc.bits(s)); q, y, x = sc.find(L, t, big)
            if q >= MARK: out.append(dict(id=i, text=s, x=x*k+o, y=y, w=(t[0].shape[1]-1)*k, h=t[0].shape[0]-1, score=round(q, 3)))
    out.sort(key=lambda e: (-e['w']*e['h'], -e['score'])); keep = []
    for e in out:                                   # drop strings that are only a piece of a longer one, and repeats
        hit = next((f for f in keep if e['x'] >= f['x']-2 and e['x']+e['w'] <= f['x']+f['w']+2 and abs(e['y']-f['y']) < 9), None)
        if hit:
            if hit['text'] == e['text'] and e['id'] not in hit['id']: hit['id'] += ', '+e['id']
        else: keep.append(e)
    keep.sort(key=lambda e: (e['y'], e['x'])); return r, im.size, keep
if __name__ == '__main__':
    run = max((ROOT/'work/playtests').iterdir()); J = json.loads((run/'screenshots.json').read_text('utf-8')); UI.mkdir(exist_ok=True); D = {}
    with Pool(9) as p:
        for r, (W, H), E in p.imap(one, [(r, run/r['file']) for r in J if r['result'] != 'before']):
            if not E: continue
            n = f"{r['id']:04d}-"+re.sub('[^a-z0-9]+', '-', f"{r['stage']} {r['screen']}".lower()).strip('-'); im = Image.open(run/r['file']).convert('RGB')
            z = 1280//W; vy = 960/224; S = Image.new('RGB', (1280+430, 960), (24, 24, 24)); S.paste(im.resize((1280, 960), 0)); g = ImageDraw.Draw(S)
            for k, e in enumerate(E, 1):
                x, y = e['x']*z, e['y']*vy; c = ((255, 90, 90), (90, 220, 255), (120, 255, 120), (255, 220, 90))[k % 4]
                g.rectangle((x-3, y-3, x+e['w']*z+3, y+e['h']*vy+3), outline=c, width=2); g.text((max(x-26, 2), y+8), str(k), fill=c, font_size=20)
                g.text((1290, 10+k*46), f"{k}  {e['id'][:40]}", fill=c, font_size=16); g.text((1290, 28+k*46), f"   x {e['x']} y {e['y']} w {e['w']} h {e['h']}", fill=(220, 220, 220), font_size=16)
            S.save(UI/f'{n}.png'); D[n] = dict(screen=r['screen'], route=r['route'], build=r['build'], width=W, height=224, elements=E)
            print(n, len(E))
    (UI/'ui.json').write_text(json.dumps(D, indent=1), 'utf-8')
