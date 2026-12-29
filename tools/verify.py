"""Check the built image against the original and the translation.  py -3.11 verify.py
Reads everything back from the finished .bin: file table -> scripts, original reference sites -> strings."""
import json, struct, sys
from collections import defaultdict
import numpy as np
from disc import ROOT, SRC
from cdsector import make_form1
import build, font, vwf
from build import pairs, BASE, CODE_END, OVBASE, load, enc, NAMES, FIXED, FULL
P = build.OUT/f'{build.NAME}.bin'; bad = []; f = open(P, 'rb'); g = open(SRC, 'rb'); note = print
def raw(h, l): h.seek(l*2352); return h.read(2352)
def rd(h, l, n): return b''.join(raw(h, l+i)[24:2072] for i in range((n+2047)//2048))[:n]
def err(*a): bad.append(a); print('BAD', *a)
# 1. bytes outside the touched sectors
touched = set(json.loads((build.OUT/'touched.json').read_text())); diff = set(); N = 316714; C = 4096
assert P.stat().st_size == SRC.stat().st_size == N*2352
for s in range(0, N, C):
    f.seek(s*2352); g.seek(s*2352); a = f.read(C*2352); b = g.read(C*2352)
    if a != b:
        x = (np.frombuffer(a, 'u1') != np.frombuffer(b, 'u1')).reshape(-1, 2352).any(1); diff |= {s+int(i) for i in np.nonzero(x)[0]}
if not diff <= touched: err('sectors changed but not declared', sorted(diff-touched)[:9])
for l in diff:
    r = raw(f, l)
    if make_form1(l, r[16:20], r[24:2072]) != r: err('sector checksum', l)
note('sectors differing', len(diff), 'declared', len(touched))
# 2. file table
exe = rd(f, 28, 995328); old = rd(g, 28, 995328); un = lambda b: (b >> 4)*10+(b & 15)
def ent(e, i):
    m, s, r, _, z = struct.unpack_from('<4BI', e, 0xB97F8+8*i); return (un(m)*60+un(s))*75+un(r)-150, z
S = defaultdict(list); O = defaultdict(list)
for r in load('script.json'): S[int(r['id'][:4])].append(r)
for r in load('overlay.json'): O[int(r['id'][:4])].append(r)
tbl = {i for i in range((0xBEA68-0xB97F8)//8) if ent(exe, i) != ent(old, i)}
if tbl - set(S) - set(O): err('unexpected table changes', tbl)
# 3. scripts
n = 0
for i, rs in S.items():
    l, z = ent(exe, i); b = rd(f, l, z); k = struct.unpack_from('<I', b)[0]//4; off = struct.unpack_from('<%dI' % k, b)
    if k-1 != len(rs) or b[off[-1]:off[-1]+2] != b'\xff\xff' or list(off) != sorted(off) or off[-1]+2 > z: err('script structure', i); continue
    for r, o in zip(rs, off):
        s = b[o:b.index(b'\0', o)]; n += 1
        if s != (enc(r['en']) if 'en' in r and i != 21 else r['jp'].encode('cp932')): err('script row', r['id'], s)
note('script rows', n)
# 4. strings: every place that referred to a string now leads to its translation
def follow(mem, va):
    def at(v):
        for base, b in mem:
            if base <= v < base+len(b): return b[v-base:b.index(b'\0', v-base)]
        raise ValueError(hex(v))
    s = at(va)
    if s[:1] == b'\x7f': s = at(0x80000000 | (s[1] & 127) << 14 | (s[2] & 127) << 7 | s[3] & 127 | (va & 0x60000000))
    return s
def refs(o, n, base, recs, mem, code_end, ptr0, tag):
    want = {base+x: (j, e) for x, j, e in recs}; c = 0; seen = set()
    for p in range(ptr0, len(o)-3, 4):
        v = struct.unpack_from('<I', o, p)[0]
        if v in want: seen.add(v); c += 1; q = struct.unpack_from('<I', n, p)[0]; t = follow(mem, q); t == want[v][1] or err(tag, hex(v-base), t, want[v][1])
    if code_end:
        for v, l in pairs(o, code_end).items():
            if v not in want: continue
            for h, a in l:
                seen.add(v); c += 1; hi, lo = struct.unpack_from('<H', n, h)[0], struct.unpack_from('<h', n, a)[0]; t = follow(mem, (hi << 16)+lo)
                t == want[v][1] or err(tag, 'code', hex(v-base), t, want[v][1])
    if set(want)-seen: err(tag, 'never referenced', [hex(v-base) for v in set(want)-seen])
    return len(want), c
recs = []
for r in load('exe.json'):
    o = int(r['id'][4:], 16); j = r['jp'].encode('cp932')
    if 'en' not in r: continue
    if o in FIXED: exe[o:o+len(j)+1] == FIXED[o].ljust(len(j)+1, b'\0') or err('fixed title', hex(o)); continue
    recs.append((o, j, FULL('AbalaBurn '+r['en']) if o in NAMES else enc(r['en'])))
note('exe strings, references', refs(old, exe, BASE, recs, [(BASE, exe)], CODE_END, CODE_END, 'exe'))
for i, rs in O.items():
    l, z = ent(exe, i); l0, z0 = ent(old, i); b = rd(f, l, z); o = rd(g, l0, z0)
    q = [(int(r['id'][5:], 16), r['jp'].encode('cp932'), enc(r['en'])) for r in rs if 'en' in r]
    if not q: continue
    note('overlay', i, z0, '->', z, 'strings, references', refs(o, b, OVBASE, q, [(OVBASE, b), (BASE, exe)], 0, 0, f'overlay {i}'))
    keep = set(range(z0))
    for x, j, e in q: keep -= set(range(x, x+(len(j)+4)//4*4))
    for p in range(0, z0-3, 4):
        if struct.unpack_from('<I', o, p)[0]-OVBASE in {x for x, _, _ in q}: keep -= set(range(p, p+4))
    d = [k for k in keep if o[k] != b[k]]
    if d: err('overlay bytes', i, d[:5])
# 5. executable: nothing else changed
ok = set(range(0xB97F8, 0xBEA68))
for a, b in vwf.patches()[0]: ok |= set(range(a-BASE, a-BASE+len(b)))
for a, b in build.EXTRA: ok |= set(range(a, b))
va = {o+BASE for o, _, _ in recs}
for r in load('exe.json'):
    if 'en' in r: o = int(r['id'][4:], 16); ok |= set(range(o, o+(len(r['jp'].encode('cp932'))+4)//4*4))
for p in range(CODE_END, len(old)-3, 4):
    if struct.unpack_from('<I', old, p)[0] in va: ok |= set(range(p, p+4))
for v, l in pairs(old, CODE_END).items():
    if v in va: ok |= {k+d for h, a in l for k in (h, a) for d in (0, 1)}
d = [k for k in range(len(old)) if old[k] != exe[k] and k not in ok]
if d: err('executable bytes outside the plan', len(d), [hex(k) for k in d[:9]])
# title cards
for i, b in build.cards().items():
    l, z = ent(exe, i); o = rd(g, l, z); n = rd(f, l, z)
    if n != b or len(n) != len(o): err('title card', i)
    if n[:64] != o[:64] or n[64+22*128:] != o[64+22*128:]: err('title card: more than the top line changed', i)
# 6. glyphs
miss = {c for n in ('script.json', 'exe.json', 'overlay.json') for r in load(n) for c in font.norm(r.get('en') or '') if c not in font.FONT and not 1 <= ord(c) <= 15}
if miss: err('missing glyphs', miss)
print('VERIFY', 'FAILED' if bad else 'OK', len(bad)); sys.exit(bool(bad))
