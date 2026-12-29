"""Play cutscenes at fast-forward and save frames.  py -3.11 sweep.py ROW[:PART] [...]
Frames go to work/emulator/duckstation/captures/sweep/ROW_PART, one info.json per finished scene (delete it to replay).
'+b ROW:PART ...' plays scenes again and adds their frames, for captions that fell between two captures.
One process drives the private emulator directly, so a scene takes seconds."""
import json, struct, sys, time
from pathlib import Path
import scene
from play import D
sys.path.insert(0, str(D)); sys.argv, ARGS = sys.argv[:1], sys.argv[1:]
import bridge, debugger, duck
OUT = D/'captures/sweep'; SHOTS = bridge.ROOT/'screenshots'; BURST, LIMIT = 20, 600
class Emu:
    def __enter__(s):
        s.lk = bridge.lock(); bridge.desktop(); s.pid = int(duck.PIDFILE.read_text()); s.h = bridge.wait_for(lambda: duck.game_window(s.pid), 8); return s
    def __exit__(s, *a): bridge.k.ReleaseMutex(bridge.w.HANDLE(s.lk))
    def read(s, a, n):
        for k in range(4):                                    # the debug port sometimes misses a reply
            try:
                with debugger.Debugger(s.pid) as g: return g.read(a, n)
            except (TimeoutError, ConnectionError):
                if k == 3: raise
                time.sleep(.3)
    def write(s, a, b):
        with debugger.Debugger(s.pid) as g: g.expect_ok(f'M{a:x},{len(b):x}:{b.hex()}'); assert g.read(a, len(b)) == b
    def burst(s, n, sink):
        """run n screenshots long at fast-forward, then pause"""
        try:
            bridge.key(s.h, 116, True); bridge.tap(s.h, 32)
            for _ in range(n):
                seen = {p.name for p in SHOTS.iterdir()}; bridge.key(s.h, 119, True); time.sleep(.02); bridge.key(s.h, 119, False)
                t = time.time()
                while time.time()-t < 3:
                    f = next((p for p in SHOTS.iterdir() if p.name not in seen and p.suffix == '.png'), None)
                    if f:
                        try: b = f.read_bytes()
                        except OSError: b = b''
                        if b.endswith(b'IEND\xaeB`\x82'): sink(b); f.unlink(); break
                    time.sleep(.005)
        finally: bridge.key(s.h, 116, False); duck.freeze(s.h)
    def jump(s, row, part, slot=6):
        duck.change_state(s.h, 'load', slot); T0 = 0x801FE7E0
        s.write(T0, struct.pack('<6I', 0x24020000 | row, 0xA6020030, 0x24020000 | part, 0xA6020032, 2 << 26 | (0x801023A4 & 0xFFFFFFF) >> 2, 0))
        s.write(0x80197694+29*4, struct.pack('<I', T0)); bridge.tap(s.h, 32); duck.play(s.h, [([], 300), ([ord(duck.BUTTONS['circle'])], 100)]); duck.freeze(s.h)
    def script(s):
        p = struct.unpack('<I', s.read(0x801C2FE8, 4))[0]
        return scene.which(s.read(p, 256)) if 0x80010000 <= p < 0x801FFF00 else None
def sweep(e, row, part, more=''):
    p = OUT/f'{row}_{part:02d}'
    if (p/'info.json').exists() and not more: return
    p.mkdir(parents=True, exist_ok=True)
    if not more:
        for f in p.glob('*.png'): f.unlink()
    t = time.time(); e.jump(row, part); n = [0]; ids = []; st = []; quiet = 0
    def sink(b): (p/f'{more}{n[0]:03d}.png').write_bytes(b); n[0] += 1
    while n[0] < LIMIT and quiet < 2:
        e.burst(BURST, sink); s = struct.unpack('<h', e.read(0x1F80002A, 2))[0]
        if not st or st[-1][1] != s: st.append((n[0], s))
        f = e.script() if s in (29, 30) else None
        if f is not None and f not in ids: ids.append(f)
        if ids and s == 29 and any(x[1] == 30 for x in st): break      # the scene loader runs again: it would only replay
        quiet = 0 if s in (29, 30) or (not ids and n[0] < 120) else quiet+1
    if not more: (p/'info.json').write_text(json.dumps(dict(row=row, part=part, scripts=ids, states=st, frames=n[0])))
    print(row, part, ids, st[:6], n[0], f'{time.time()-t:.1f}s', flush=True)
if __name__ == '__main__':
    with Emu() as e:
        more = ARGS.pop(0)[1:] if ARGS and ARGS[0][:1] == '+' else ''      # +b: play again and add frames named b000...
        for a in ARGS:
            r, _, q = a.partition(':')
            for part in ([int(q)] if q else range(16)): sweep(e, int(r), part, more)
