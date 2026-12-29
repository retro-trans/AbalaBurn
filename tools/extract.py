"""Extract every text record to work/translation/en/*.json (keeps existing 'en').
  script.json  cutscene rows      id = FILE:ROW
  exe.json     executable strings id = exe:OFFSET
  overlay.json help/sign text in the BIN overlays  id = FILE:OFFSET
"""
import hashlib, json, re, struct
from filetable import ROOT, EXE, entries, folder, dirs
from scan_scripts import scripts
OUT = ROOT/'work/translation/en'
def raw(i): return (ROOT/f'work/source/files/{i:04d}.bin').read_bytes()
def timing(b):
    h = struct.unpack('<%dh' % (len(b)//2), b[:len(b)//2*2]); out = []; i = 0
    while i+3 < len(h) and h[i] != -1: out.append(h[i:i+4]); i += 4
    return out
def fp(s): return hashlib.sha1(s.encode()).hexdigest()[:10]
def merge(name, recs):
    p = OUT/name; old = {}
    if p.exists(): old = {r['id']: r for r in json.loads(p.read_text('utf-8'))}
    for r in recs:
        o = old.get(r['id'])
        if o and o['fp'] == r['fp']:
            for k in ('en', 'status', 'note'):
                if k in o: r[k] = o[k]
        elif o: r['status'] = 'source-changed'
    OUT.mkdir(parents=True, exist_ok=True)
    p.write_text('[\n' + ',\n'.join(json.dumps(r, ensure_ascii=False) for r in recs) + '\n]\n', 'utf-8')
    print(name, len(recs), 'translated', sum('en' in r for r in recs))
def ext_script():
    ds = dirs(); recs = []; seen = {}
    for x, b, t in scripts():
        scene = folder(ds, x['lba'])[5:]; i = x['idx']
        show = {}
        if i > 21 and not scene.endswith('000NA'):
            for a, z, p, q in timing(raw(i+1)):
                for l in (p, q):
                    if l >= 0: show.setdefault(l+2, [a, z])
        key = '\n'.join(t); dup = seen.setdefault(key, i)
        for r, s in enumerate(t):
            rec = dict(id=f'{i:04d}:{r:03d}', scene=scene, jp=s, fp=fp(s))
            if r in show: rec['frames'] = show[r]
            if dup != i: rec['same_as'] = f'{dup:04d}:{r:03d}'
            recs.append(rec)
    merge('script.json', recs)
SJ = re.compile(rb'(?:[\x81-\x9f\xe0-\xef][\x40-\x7e\x80-\xfc]|[\x08-\x0f\x20-\x7e\n])+\x01?\x00')
def strings(b, lo, hi, base):
    """NUL-terminated strings at 4-byte alignment that contain Japanese."""
    out = []; o = lo
    while o < hi:
        m = SJ.match(b, o)
        if not m or o % 4: o += 1; continue
        s = m.group()[:-1]              # a trailing 01 pulls in 'を手に入れた！'
        try: t = s.decode('cp932')
        except UnicodeDecodeError: o += 1; continue
        if any(ord(c) > 0x2fff or c in '…‥？！％' for c in t): out.append((o, t))
        o += (len(s)+4)//4*4
    return out
if __name__ == '__main__':
    ext_script()
    e = EXE.read_bytes()
    merge('exe.json', [dict(id=f'exe:{o:05x}', jp=t, fp=fp(t)) for o, t in strings(e, 0xaa900, 0xb3f00, 0)])
    r = []
    for i in range(2613, 2622):
        b = raw(i)
        first = next(k for k in range(0, len(b), 4) if struct.unpack('<I', b[k:k+4])[0] >> 16 == 0x27bd)
        r += [dict(id=f'{i}:{o:04x}', jp=t, fp=fp(t)) for o, t in strings(b, 0, min(first, len(b)), 0)]
    merge('overlay.json', r)
