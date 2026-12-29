"""Build the patched disc.  py -3.11 build.py [--unchanged]
Reads the verified original, writes work/output/AbalaBurn (English) vX.Y.Z.bin/.cue and the list of
touched sectors.  Later builds rewrite only sectors that differ, so a rebuild takes seconds.
--unchanged re-inserts the original text through the same code path and checks byte equality."""
import hashlib, json, shutil, struct, sys
from collections import defaultdict
from disc import Disc, ROOT, SRC, SHA1
from filetable import entries
from scriptfmt import parse, build as build_script
from cdsector import make_form1
import font, vwf
VERSION = '0.8.0'
OUT = ROOT/'work/output'; NAME = f'AbalaBurn (English) v{VERSION}'
T = ROOT/'work/translation/en'; RAWDIR = ROOT/'work/source/files'
BASE = vwf.BASE; EXE_LBA = 28; CODE_END = 0xAA800
OVBASE = 0x801FAF60; OVMAX = 12288
FREE_LBA = (316564, 316714)      # zero-filled sectors after the last file, outside every table entry
SPILL = (2614, 2615, 2616, 2617, 2618, 2620, 2621)
RESERVED = []
EXTRA = [(vwf.BLOCK_E+vwf.SIZE_E-BASE, 0x80121820-BASE)]   # rest of an unused routine
COPY26 = ((0xABE90, 0xAD558), (0xB28C4, 0xB33E4))      # text the game copies through a 26-byte line buffer
# save-file title parts: must stay full-width for the console's memory card screen
FULL = lambda s: ''.join('\u3000' if c == ' ' else chr(ord(c)+0xFEE0) for c in s).encode('cp932')
NAMES = {0xab510, 0xab518, 0xab520, 0xab52c, 0xab538, 0xab540, 0xab54c, 0xab558}
FIXED = {0xab57c: FULL('AbalaBurn Opt/Rank'), 0xab5ac: b'', 0xab5bc: FULL(' Lv'), 0xab5c8: FULL(' St'), 0xab5d4: FULL(' ')}
def load(n): return json.loads((T/n).read_text('utf-8'))
def enc(s): return font.norm(s).encode('ascii')
def ref(va): return bytes((0x7F, 0x80 | va >> 14 & 0x7F, 0x80 | va >> 7 & 0x7F, 0x80 | va & 0x7F))
def pairs(b, hi_end):
    """lui r,hi / addiu x,r,lo pairs: {address: [(lui offset, addiu offset)]}"""
    n = hi_end//4; w = struct.unpack('<%dI' % n, b[:n*4]); out = defaultdict(list)
    for i, x in enumerate(w):
        if x >> 26 != 15: continue
        r = x >> 16 & 31
        for k in range(i+1, min(i+24, n)):
            y = w[k]; op = y >> 26
            if op == 9 and y >> 21 & 31 == r:
                lo = y & 0xFFFF; out[((x & 0xFFFF) << 16) + (lo-65536 if lo > 32767 else lo) & 0xFFFFFFFF].append((i*4, k*4))
                if y >> 16 & 31 == r: break
            elif (op == 0 and y >> 11 & 31 == r) or (op in (8, 9, 10, 11, 12, 13, 14, 15, 32, 33, 34, 35, 36, 37, 38) and y >> 16 & 31 == r): break
    return out
class Pool:
    def __init__(s, spans):
        s.f = []
        for a, b in sorted(spans):
            if s.f and s.f[-1][1] == a: s.f[-1][1] = b
            else: s.f.append([a, b])
        for x, y in RESERVED:
            for q in list(s.f):
                if q[0] <= x < q[1]: s.f.remove(q); s.f += [p for p in ([q[0], x], [y, q[1]]) if p[1] > p[0]]
        s.cache = {}
    def put(s, img, data, base):
        if data in s.cache: return s.cache[data]
        for k, a in s.cache.items():                     # share the tail of a longer string
            if k.endswith(data): return a+len(k)-len(data)
        c = [q for q in s.f if q[1]-q[0] >= len(data)]
        if not c: s.short = getattr(s, 'short', 0)+len(data); return base
        q = min(c, key=lambda q: q[1]-q[0]); a = q[0]; q[0] += len(data)
        img[a:a+len(data)] = data; s.cache[data] = a+base; return a+base
def place(img, base, recs, code_end, ptr_from, long_ok, pool_extra=(), over=None):
    """Reflow strings and fix every pointer.  recs: [(offset, original bytes, new bytes)]"""
    src = bytes(img); prs = pairs(src, code_end) if code_end else {}
    ptr = defaultdict(list)
    for o in range(ptr_from, len(src)-3, 4): ptr[struct.unpack_from('<I', src, o)[0]].append(o)
    spans = [(o, o+(len(j)+4)//4*4) for o, j, e in recs]
    for a, b in spans: img[a:b] = bytes(b-a)
    pool = Pool(spans + list(pool_extra)); lost = []
    def put(data):
        if over and data not in pool.cache and not any(q[1]-q[0] >= len(data) for q in pool.f) and not any(k.endswith(data) for k in pool.cache):
            return over[0].put(over[1], data, BASE)
        return pool.put(img, data, base)
    for o, j, e in sorted(recs, key=lambda r: -len(r[2])):
        va = o+base
        if not ptr[va] and not prs.get(va): lost.append(hex(o)); continue
        d = e+b'\0'
        if not long_ok(o, e): d = ref(put(d))+b'\0'
        n = put(d)
        for p in ptr[va]: struct.pack_into('<I', img, p, n)
        for h, l in prs.get(va, []):
            struct.pack_into('<H', img, h, (n+0x8000) >> 16 & 0xFFFF); struct.pack_into('<H', img, l, n & 0xFFFF)
    if getattr(pool, 'short', 0): raise SystemExit(f'string pool short by {pool.short} bytes (base {base:#x}, {len(src)} byte file, pool {sum(b-a for a, b in spans)})')
    return lost, sum(b-a for a, b in pool.f), pool
def cards():
    """chapter title cards: original TIM with the PNG's 16 greys as pixels"""
    import numpy as np, tim; from PIL import Image
    out = {}
    for p in sorted((T/'cards').glob('*.png')):
        i = int(p.stem); b = bytearray((RAWDIR/f'{i}.bin').read_bytes()); t = next(tim.tims(bytes(b))); a = np.asarray(Image.open(p).convert('L'))//17
        px = (a[:, ::2] | a[:, 1::2] << 4).astype('u1'); assert px.shape == t['pix'].shape; b[t['pixoff']:t['pixoff']+px.size] = px.tobytes(); out[i] = bytes(b)
    return out
def make(unchanged=False):
    """-> {lba: 2048-byte user data}"""
    d = Disc(); es = {x['idx']: x for x in entries()}; sec = {}
    exe = bytearray((ROOT/'work/source/SLPS_012.80').read_bytes()); log = []
    def put(lba, data):
        data = data.ljust((len(data)+2047)//2048*2048, b'\0')
        for i in range(0, len(data), 2048): sec[lba+i//2048] = data[i:i+2048]
    # cutscene scripts
    S = defaultdict(list); nxt = FREE_LBA[0]
    for r in load('script.json'): S[int(r['id'][:4])].append(r)
    for f, rs in S.items():
        if f == 21: continue                             # staff roll: already English
        old = (RAWDIR/f'{f:04d}.bin').read_bytes()
        rows = [r['jp'].encode('cp932') for r in rs] if unchanged else [enc(r['en']) for r in rs]
        new = build_script(rows); assert parse(new) == rows; x = es[f]; lba = x['lba']; secs = (len(new)+2047)//2048
        if unchanged: assert new == old
        if secs > (x['size']+2047)//2048:
            lba = nxt; nxt += secs; assert nxt <= FREE_LBA[1]; log.append(f'moved script {f} to LBA {lba} ({len(new)} bytes)')
        put(lba, new); m = lba+150; bcd = lambda n: n//10 << 4 | n % 10
        exe[x['tbl']:x['tbl']+8] = bytes((bcd(m//4500), bcd(m//75 % 60), bcd(m % 75), 0)) + struct.pack('<I', len(new))
    if not unchanged:
        # executable strings
        recs = []
        for r in load('exe.json'):
            o = int(r['id'][4:], 16)
            if 'en' not in r: continue
            if o in FIXED: exe[o:o+len(r['jp'].encode('cp932'))+1] = FIXED[o].ljust(len(r['jp'].encode('cp932'))+1, b'\0'); continue
            recs.append((o, r['jp'].encode('cp932'), FULL('AbalaBurn '+r['en']) if o in NAMES else enc(r['en'])))
        lost, left, xpool = place(exe, BASE, recs, CODE_END, CODE_END, lambda o, e: len(e) <= 26 or not any(a <= o < b for a, b in COPY26), pool_extra=EXTRA)
        log.append(f'exe: {len(recs)} strings, {left} bytes left, unreferenced {lost}')
        # overlays
        O = defaultdict(list)
        for r in load('overlay.json'):
            if 'en' in r: O[int(r['id'][:4])].append((int(r['id'][5:], 16), r['jp'].encode('cp932'), enc(r['en'])))
        for f, recs in O.items():
            b = bytearray((RAWDIR/f'{f:04d}.bin').read_bytes()); n = len(b); x = es[f]
            # spill into the unused tail of the last sector (checked: only 2619 uses memory past its own
            # end, a variable at 0x801FDB64, so it keeps its size and overflows into the executable)
            m = (n+2047)//2048*2048; assert m <= OVMAX; b += bytes(m-n)
            lost, left, _ = place(b, OVBASE, recs, 0, 0, lambda o, e: len(e) <= 26 and not any(8 <= c <= 15 for c in e), pool_extra=[(n, m)] if f in SPILL else (), over=None if f in SPILL else (xpool, exe))
            end = max((i for i in range(n, m) if b[i]), default=n-2)+2; assert len(b) == m
            put(x['lba'], bytes(b)); struct.pack_into('<I', exe, x['tbl']+4, max(n, min(m, (end+3)//4*4))); log.append(f'overlay {f}: {len(recs)} strings, size {n} -> {max(n, end)}, unreferenced {lost}')
        if getattr(xpool, 'short', 0): raise SystemExit(f'executable pool short by {xpool.short}')
        log.append(f'exe pool left after overlays: {sum(b-a for a, b in xpool.f)}')
        for a, b in vwf.patches()[0]: exe[a-BASE:a-BASE+len(b)] = b
    if not unchanged:
        for i, b in cards().items(): put(es[i]['lba'], b)
    put(EXE_LBA, bytes(exe)); return sec, log, d
def main():
    un = '--unchanged' in sys.argv; sec, log, d = make(un); print('\n'.join(log))
    changed = {l: b for l, b in sec.items() if d.read(l, 2048) != b}
    print('sectors written', len(sec), 'changed', len(changed))
    if un: print('UNCHANGED BUILD', 'OK' if not changed else 'DIFFERS'); return
    raws = {}
    for l, b in changed.items():
        sub = d.subheader(l)
        if sub == b'\0\0\0\0': sub = b'\0\0\x08\0'       # plain Form 1 data
        raws[l] = make_form1(l, sub, b)
    OUT.mkdir(exist_ok=True); p = OUT/f'{NAME}.bin'; t = OUT/'touched.json'
    if not p.exists():
        if hashlib.sha1(SRC.read_bytes()).hexdigest() != SHA1: raise SystemExit('source image is not the expected dump')
        shutil.copyfile(SRC, p); old = []
    else: old = json.loads(t.read_text())
    t.write_text(json.dumps(sorted(set(old) | set(raws))))
    with open(p, 'r+b') as f:
        for l in sorted(set(old) | set(raws)): f.seek(l*2352); f.write(raws.get(l) or d.raw(l))
    t.write_text(json.dumps(sorted(raws)))
    (OUT/f'{NAME}.cue').write_text(f'FILE "{NAME}.bin" BINARY\n  TRACK 01 MODE2/2352\n    INDEX 01 00:00:00\n')
    (OUT/'build.id').write_text(hashlib.sha1(b''.join(raws[l] for l in sorted(raws))).hexdigest())      # identifies the build in playtests
    print('wrote', p)
if __name__ == '__main__': main()
