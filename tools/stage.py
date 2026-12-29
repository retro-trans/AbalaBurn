"""Load any stage and page every message through the real message box.  py -3.11 stage.py STAGE [STAGE...]   (0-7)
Checkpoint 6 (character select) is needed.  Frames: captures/stage/N, results: work/source/stagecheck.json.
How: a trampoline forces the stage number (+0x68 of the state struct) when state 12 loads the stage; at the first
message box the box's list pointer is aimed at a list in the cutscene tile buffer (free during stages)."""
import json, struct, sys, time
import numpy as np
from PIL import Image
import io
import sweep, sweepcheck as sc, build, font, vwf
from sweep import Emu, bridge, duck, debugger, D
OUT = D/'captures/stage'; T0 = 0x801FE7E0; LIST = 0x801FDB6C
def tap(e, b, ms=700): bridge.tap(e.h, 32); duck.play(e.h, [([ord(duck.BUTTONS[b])], 60), ([], ms)]); duck.freeze(e.h)
def wait(e, ms, fast=False):
    fast and bridge.key(e.h, 116, True); bridge.tap(e.h, 32); time.sleep(ms/1000); fast and bridge.key(e.h, 116, False); duck.freeze(e.h)
def state(e): return struct.unpack('<h', e.read(0x1F80002A, 2))[0]
def snap(e):
    got = []; r = sweep.SHOTS; seen = {p.name for p in r.iterdir()}; bridge.tap(e.h, 119); t = time.time()
    while time.time()-t < 5:
        f = next((p for p in r.iterdir() if p.name not in seen), None)
        if f:
            try: b = f.read_bytes()
            except OSError: b = b''                     # still being written
            if b.endswith(b'IEND\xaeB`\x82'): f.unlink(); return b
        time.sleep(.01)
def load(e, n):
    duck.change_state(e.h, 'load', 6); wait(e, 200); tap(e, 'circle', 300)
    for _ in range(40):
        if state(e) == 30: break
        wait(e, 150, True)
    e.write(T0, struct.pack('<4I', 0x24020000 | n, 0xA6020068, 2 << 26 | (0x80102324 & 0xFFFFFFF) >> 2, 0)); e.write(0x80197694+12*4, struct.pack('<I', T0))
    for _ in range(60):
        if state(e) == 12: break
        tap(e, 'start', 150)
W = lambda d, a: struct.unpack_from('<I', d, a & 0x1FFFFF)[0]
def cstr(d, a):
    a &= 0x1FFFFF; s = d[a:d.index(b'\0', a)]
    return cstr(d, 0x80000000 | (s[1] & 127) << 14 | (s[2] & 127) << 7 | s[3] & 127) if s[:1] == b'\x7f' else s
def box(d):
    """find the message box struct: +6 line index, +8 pointer to the list being shown"""
    ov = range(build.OVBASE, build.OVBASE+0x2C04, 4)
    for a in range(0x801BF000, 0x801E8000, 4):
        L = W(d, a+8)
        if L in ov and W(d, L) in range(ov.start, ov.stop) and struct.unpack_from('<h', d, (a+6) & 0x1FFFFF)[0] in range(0, 40):
            if 32 <= d[W(d, L) & 0x1FFFFF] < 128: yield a, L, struct.unpack_from('<h', d, (a+6) & 0x1FFFFF)[0]
def seg(t):
    """longest run without button icons"""
    return max(''.join(c if ord(c) > 31 else '\0' for c in t).split('\0'), key=font.width)
ORDER = {}                                              # stage number -> overlay file, read from the load lists
def pointers(d, f):
    """(id, text, pointer in RAM) of every message of overlay f plus the shared pickup and trap messages"""
    orig = (build.RAWDIR/f'{f:04d}.bin').read_bytes(); out = []
    sites = {}
    for o in range(0, len(orig)-3, 4): sites.setdefault(struct.unpack_from('<I', orig, o)[0], build.OVBASE+o)
    for r in build.load('overlay.json'):
        if r['id'].startswith(f'{f}:') and 'en' in r: out.append((r['id'], r['en'], W(d, sites[build.OVBASE+int(r['id'][5:], 16)])))
    ex = (ROOT/'work/source/SLPS_012.80').read_bytes(); st = {}
    for o in range(build.CODE_END, len(ex)-3, 4): st.setdefault(struct.unpack_from('<I', ex, o)[0], build.BASE+o)
    a, b = build.COPY26[1]
    for r in build.load('exe.json'):
        o = int(r['id'][4:], 16)
        if a <= o < b and r.get('en') and build.BASE+o in st: out.append((r['id'], r['en'], W(d, st[build.BASE+o])))
    return out
def opened(e):
    """run until the stage plays and its first message box is open"""
    for _ in range(80):
        if state(e) == 20 and list(box(ram(e))): wait(e, 700); return
        wait(e, 200, True)
def ram(e): return e.read(0x80000000, 0x200000)
if __name__ == '__main__':
    from disc import ROOT
    RES = ROOT/'work/source/stagecheck.json'; res = json.loads(RES.read_text()) if RES.exists() else {}
    with Emu() as e:
        for n in map(int, sweep.ARGS):
            t0 = time.time(); p = OUT/str(n); p.mkdir(parents=True, exist_ok=True); load(e, n); opened(e); (p/'intro.png').write_bytes(snap(e))
            d = ram(e); ovl = d[build.OVBASE & 0x1FFFFF:][:64]
            f = next(i for i in range(2614, 2622) if (build.RAWDIR/f'{i}.bin').read_bytes()[-256:-64] in d[build.OVBASE & 0x1FFFFF:][:0x2C04])
            hits = list(box(d)); print('stage', n, 'overlay', f, 'box', [(hex(a), hex(L), i) for a, L, i in hits][:4])
            M = [m for m in pointers(d, f) if m[0].startswith(str(f)) or n == 0]; a, L, i0 = hits[0]
            e.write(LIST, struct.pack(f'<{len(M)+3}I', *[M[0][2]]*2, *[m[2] for m in M], 0)); e.write(a+8, struct.pack('<I', LIST)); e.write(a+6, struct.pack('<h', 0))
            ok = {}
            for page in range(len(M)//2+2):
                tap(e, 'circle', 330); q = p/f'page{page:03d}.png'; q.write_bytes(snap(e)); lit = sc.frame(q) > 225
                for i, t, _ in M[max(0, page*2-2):page*2+4]:
                    if ok.get(i, 0) < .999: ok[i] = max(ok.get(i, 0), sc.find(lit, sc.bits(seg(t)))[0])
            miss = [i for i, t, _ in M if ok.get(i, 0) < sc.PASS]; res[str(n)] = dict(overlay=f, lines=len(M), missing=miss); RES.write_text(json.dumps(res))
            print(f'  {len(M)-len(miss)}/{len(M)} messages matched on screen, missing {miss[:10]}  {time.time()-t0:.0f}s', flush=True)
