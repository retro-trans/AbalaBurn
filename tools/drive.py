"""Play the game by button input, looking at RAM (read only).  Import Drive; coordinates are found by stage tools."""
import struct, time
import sweep
from stage import snap, state
from sweep import Emu, bridge, duck
class Drive(Emu):
    def go(s, *acts, fast=False):
        """acts: 'up+square:300', 'wait:200' ..."""
        if fast: bridge.key(s.h, 116, True)
        bridge.tap(s.h, 32)
        try: duck.play(s.h, [duck.parse_action(a) for a in acts])
        finally:
            if fast: bridge.key(s.h, 116, False)
            duck.freeze(s.h)
    def roll(s, *acts):
        """like go, but keys shared by neighbouring steps stay down: 'down:50', 'down+right:50', 'right+square:60'"""
        bridge.tap(s.h, 32); held = set()
        try:
            for a in acts:
                keys, ms = duck.parse_action(a); keys = set(keys)
                for k in held-keys: bridge.key(s.h, k, False)
                for k in keys-held: bridge.key(s.h, k, True)
                held = keys; time.sleep(ms/1000)
        finally:
            for k in held: bridge.key(s.h, k, False)
            duck.freeze(s.h)
    def st(s): return state(s)
    def ram(s): return s.read(0x80000000, 0x200000)
    def pic(s, p): open(p, 'wb').write(snap(s))
    P, A = 0x801EC650, 0x801D540E
    def pos(s): return struct.unpack('<3i', s.read(s.P, 12))
    def ang(s): return struct.unpack('<h', s.read(s.A, 2))[0] % 4096
    LO, HI = 0x801C0000, 0x801FA000
    def look(s):
        """(player (x,y,z), heading, [(address, x, y, z) of every other upright model])"""
        import numpy as np
        d = s.read(s.LO, s.HI-s.LO); h = np.frombuffer(d, '<i2').astype(int); t = np.arange(10, len(h)-6, 2)
        m = lambda k: h[t-10+k]
        ok = (m(1) == 0) & (m(3) == 0) & (m(4) == 4096) & (m(5) == 0) & (m(7) == 0) & (m(0) == m(8)) & (m(2) == -m(6)) & (abs(m(0)**2+m(2)**2-4096**2) < 40000)
        w = lambda i: struct.unpack_from('<3i', d, i*2); out = []
        for i in t[ok]:
            x, y, z = w(i); a = s.LO+int(i)*2
            if a != s.P and max(abs(x), abs(y), abs(z)) < 60000 and (x or z): out.append((a, x, y, z))
        return w((s.P-s.LO)//2), struct.unpack_from('<h', d, s.A-s.LO)[0] % 4096, out
    def aim(s, x, z, tol=90, tries=6):
        """turn with L2/R2 until facing (x, z)"""
        import math
        for _ in range(tries):
            p, a = s.pos(), s.ang(); d = (round(math.atan2(x-p[0], z-p[2])*2048/math.pi)-a+2048) % 4096-2048
            if abs(d) < tol: return d
            s.go(f"{'r2' if d > 0 else 'l2'}:{max(35, min(1500, int(abs(d)*.8)))}", 'wait:60')
        return d
