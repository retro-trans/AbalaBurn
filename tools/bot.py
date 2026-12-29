"""Play an adventure stage with button presses only (RAM is read, never written).
from bot import Bot;  with Bot(run_folder) as b: b.walk([(mapx, mapy), ...])
The walkable mask comes from the game's own Map screen; every new message box is saved as a picture."""
import hashlib, heapq, io, math, struct, time
from pathlib import Path
import numpy as np
from PIL import Image
from drive import Drive
from sweep import duck
from stage import snap
OX, OY = 95, 50                                      # map picture area inside the 320x240 screen
H = 132                                              # rows of the map picture that are used
AXES = (0, 1, 1, 1)                                  # map row follows world axis AXES[0] (0 = x, 1 = z) with sign AXES[1]; column: AXES[2], AXES[3]
FIX = None                                           # (column, row, z, x, units per column, units per row) once a stage's map scale is known
def setup(stage):
    """stage 1's map has south on top of +x; the others are drawn with +x to the right and +z up"""
    global OY, H, AXES, FIX
    if stage == 2: FIX = (7.5, 15, 16000, -17800, 314.4, 291)
    if stage == 3: FIX = (104.5, 129, -18000, 13100, 305., 288.)
    if stage != 1: OY, H, AXES = 43, 136, (1, -1, 0, 1)
def mask(im, seed, hi=132, open3=True, test=None):
    a = np.asarray(im.convert('RGB')).astype(int)[OY:OY+H, OX:OX+128]; m = test(a) if test else (a[..., 0] < hi) & (a[..., 1] < 88) & (a[..., 0] > 70); k = m.copy()
    if open3:
        k = np.zeros_like(m)
        for dy in range(3):                          # opening 3x3: drops the seams of the planks
            for dx in range(3):
                q = np.ones_like(m)
                for y in range(3):
                    for x in range(3): q &= np.roll(m, (dy-y, dx-x), (0, 1))
                k |= q
    k[0] = k[-1] = 0; k[:, 0] = k[:, -1] = 0; return k
def depth(m):
    d = np.zeros(m.shape, int); c = m.copy()
    while c.any(): d += c; c = c & np.roll(c, 1, 0) & np.roll(c, -1, 0) & np.roll(c, 1, 1) & np.roll(c, -1, 1)
    return d
def route(m, a, b):
    """cells (y, x) from a to b, staying near the middle of the paths"""
    d = depth(m); near = lambda p: min(zip(*np.nonzero(m)), key=lambda q: math.dist(p, q)); a, b = near(a), near(b); Q = [(0, a, None)]; P = {}
    while Q:
        c, p, q = heapq.heappop(Q)
        if p in P: continue
        P[p] = q
        if p == b: break
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
            n = (p[0]+dy, p[1]+dx)
            if n not in P and 0 <= n[0] < m.shape[0] and 0 <= n[1] < m.shape[1] and m[n]: heapq.heappush(Q, (c+math.hypot(dy, dx)*(1+4/d[n]**2), n, p))
    if b not in P: raise ValueError('no way on the map')
    r = [b]
    while P[r[-1]]: r.append(P[r[-1]])
    return r[::-1]
class Bot(Drive):
    def __init__(s, out): s.out = Path(out); s.out.mkdir(parents=True, exist_ok=True); s.seen = set(); s.shots = []; s.log = []; s.miss = {}; s.att = 0; s.hits = {}; s.side = 'left'; s.jam = None
    def see(s):
        s.im = Image.open(io.BytesIO(snap(s))).convert('RGB'); a = np.asarray(s.im).astype(int) if s.im.size == (320, 240) else np.zeros((240, 320, 3), int)
        r = a[195:238, 45:275]; s.box = ((r[..., 2] > 60) & (r[..., 0] < 20) & (r[..., 1] < 20)).mean() > .5
        g = a[23, 12:146]; s.hp = int(((g[:, 1] > g[:, 0]+15) & (g[:, 1] > 90)).sum()); g = a[23, 204:306]; s.ehp = int(((g[:, 1] > g[:, 0]+15) & (g[:, 1] > 90)).sum())
        s.bar = min((np.abs(a[y, 250:300]-c).sum(1) < 60).mean() for y, c in ((18, (193, 174, 37)), (27, (233, 204, 45)))) > .8     # both gold frame lines: is an enemy bar on screen at all?
        if not s.bar: s.ehp = 0
        return a
    def keep(s, name):
        h = hashlib.md5(np.asarray(s.im)[193:240, 34:285].tobytes() if s.box else s.im.tobytes()).hexdigest()
        if h in s.seen: return
        s.seen.add(h); p = s.out/f'{len(list(s.out.glob("*.png"))):03d}-{name}.png'; s.im.save(p); s.shots.append(p)
    def talk(s, n=12):
        """read every open message box"""
        k = 0
        while s.box and k < n: s.go('wait:350'); s.see(); s.keep('msg'); s.go('circle:80', 'wait:250'); s.see(); k += 1
        return k
    def foes(s, p, L, R): return sorted((math.dist((q[1], q[3]), (p[0], p[2])), q) for q in L if q[0] > 0x801D8000 and abs(q[2]-p[1]) < 900 and math.dist((q[1], q[3]), (p[0], p[2])) < R)
    K, X0, Z0, MX, MY = 300., 7500, 8300, 86.5, 83.5          # stage map scale: cell (MY, MX) is world (X0, Z0)
    def cell(s, p):
        if FIX: return round(FIX[1]+(FIX[2]-p[2])/FIX[5]), round(FIX[0]+(p[0]-FIX[3])/FIX[4])
        w = (p[0]-s.X0, p[2]-s.Z0); return (round(s.MY+AXES[1]*w[AXES[0]]/s.K), round(s.MX+AXES[3]*w[AXES[2]]/s.K))
    def world(s, c):
        if FIX: return FIX[3]+(c[1]-FIX[0])*FIX[4], FIX[2]-(c[0]-FIX[1])*FIX[5]
        w = [0, 0]; w[AXES[0]] = AXES[1]*(c[0]-s.MY)*s.K; w[AXES[2]] = AXES[3]*(c[1]-s.MX)*s.K; return s.X0+w[0], s.Z0+w[1]
    def anchor(s, slot=7):
        """open the Map screen, find our blinking marker and re-anchor cell()/world() on it (maps are not drawn to one scale)"""
        p = s.pos(); d = None; duck.change_state(s.h, 'save', slot); s.go('start:80', 'wait:400', *['down:60', 'wait:120']*3, 'start:80', 'wait:900'); F = []
        for _ in range(9): s.see(); F.append(np.asarray(s.im).astype(int)[OY:OY+H, OX:OX+128]); s.go('wait:110')
        F = np.stack(F); y, x = np.nonzero((F.max(0)-F.min(0)).sum(2) > 60)          # only the marker blinks
        if 6 < len(x) < 60: d = (float(y.mean()), float(x.mean()))
        s.mapim = s.im; duck.change_state(s.h, 'load', slot); s.go('wait:80')
        if d: s.X0, s.Z0, s.MY, s.MX = p[0], p[2], d[0], d[1]
        return d
    def fireball(s): s.roll('up:50', 'up+right:50', 'right:50', 'down+right:50', 'down:50', 'down+square:80', 'wait:350')
    def fight(s, d, q):
        s.aim(q[1], q[3], 100, 2)
        if d > 1000: s.go(f'up:{int(max(100, min(700, (d-750)/1.4)))}'); return
        A = [('jump kick', 900), ('low kick', 480), ('combo', 480), ('sweep', 480), ('fire', 1000)]; n, r = A[s.att % len(A)]
        if d > r: s.go(f'up:{int(max(60, (d-r+80)/1.4))}'); return 'near'
        s.hits[n] = s.hits.get(n, 0)+1
        if n == 'fire': s.fireball()
        else: s.go(*{'jump kick': ('up+cross:120', 'up:120', 'triangle:80', 'wait:250'), 'low kick': ('circle:70', 'wait:150', 'circle:70', 'wait:150'),
                     'combo': ('square:60', 'wait:60', 'square:60', 'wait:60', 'triangle:60', 'wait:220'), 'sweep': ('down+circle:80', 'wait:250')}[n])
    def walk(s, m, goal, limit=60, near=1500, foe=lambda q: 0x801DF000 < q[0] < 0x801EC000 and q[1]):
        """follow the map to cell goal; fight what comes near; stop at a new message, when stuck or after limit seconds"""
        t = time.time(); stuck = 0; last = None; chase = 0
        while time.time()-t < limit:
            s.see()
            if s.box: s.talk(); s.log.append('talk'); continue
            p, a, L = s.look(); c = s.cell(p)
            if math.dist(c, goal) < 2: return 'there', p, s.hp
            F = [f for f in s.foes(p, L, near) if foe(f[1]) and s.miss.get(f[1][0], 0) < 11]
            if F and chase < 25:
                chase += 1; h = s.ehp; near2 = s.fight(*F[0]); s.see(); k = F[0][1][0]
                if F[0][0] < 1000 and near2 != 'near':
                    bad = s.ehp == h or (s.ehp == 0 and h == 0); s.miss[k] = s.miss.get(k, 0)+1 if bad else 0; s.att += bad      # keep what works, else try the next attack
                continue   # scenery never loses health
            if last and math.dist((p[0], p[2]), last) < 90: stuck += 1
            else: stuck = 0; chase = max(0, chase-2)
            last = (p[0], p[2])
            if stuck > 9: s.see(); return 'stuck', p, a, c, s.hp
            r = route(m, c, goal); w = s.world(r[min(4, len(r)-1)]); s.aim(*w, 110, 3); d = math.dist(w, (p[0], p[2])); ms = int(max(120, min(900, d/1.3))); s.go(f'up:{ms}'); q = s.pos()
            if math.dist((p[0], p[2]), (q[0], q[2])) < ms*.35:          # blocked: step aside, first to the side that worked last time
                same = s.jam and math.dist(s.jam[0], (q[0], q[2])) < 700; n = s.jam[1]+1 if same else 0; s.jam = ((q[0], q[2]), n)
                if same: s.side = 'right' if s.side == 'left' else 'left'
                s.go('up+cross:260', 'up:350', 'wait:300'); u = s.pos()     # ledges first
                if math.dist((u[0], u[2]), (q[0], q[2])) < 150 and n % 2 == 0:            # higher ledges need a run-up: back off, then jump at speed
                    s.go('down:650', 'wait:80'); s.aim(*w, 60, 4); s.go('up:190', 'up+cross:120', 'up:620', 'wait:200'); u = s.pos()
                if math.dist((u[0], u[2]), (q[0], q[2])) < 150: s.go(f'{s.side}:{450+120*n}', f'up+{s.side}:400', 'up:400')
        return 'time', p, a, c, s.hp
