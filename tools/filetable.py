"""The game hides its files from ISO9660; the exe holds {CdlLOC, size} pairs.
py -3.11 filetable.py   -> work/source: the executable, every file of the table and a list of them (run this first)"""
import struct
from disc import Disc, ROOT
EXE = ROOT/'work/source/SLPS_012.80'
TBL = 0xb97f8; XA = 0xbe9e8; END = 0xbea68
ub = lambda b: (b >> 4)*10 + (b & 15)
def entries():
    """idx = position in the table (holes are kept, so idx is stable)."""
    e = EXE.read_bytes(); out = []
    for i, o in enumerate(range(TBL, END, 8)):
        m, s, f, z = e[o:o+4]; size = struct.unpack('<I', e[o+4:o+8])[0]
        if size == 0: continue
        assert z == 0 and all((b & 15) < 10 and b < 0xA0 for b in (m, s, f)), hex(o)
        out.append(dict(idx=i, tbl=o, lba=ub(m)*4500+ub(s)*75+ub(f)-150, size=size, xa=o >= XA))
    return out
def dirs():
    """(lba, path) for each directory, to name files by folder."""
    d = Disc(); out = []
    def walk(l, p):
        b = d.read(l, 2048); o = 0
        while o < 2048 and b[o]:
            r = b[o:o+b[o]]; o += b[o]; n = r[33:33+r[32]]
            if n in (b'\0', b'\1') or not r[25] & 2: continue
            x = struct.unpack('<I', r[2:6])[0]; out.append((x, p+n.decode())); walk(x, p+n.decode()+'/')
    walk(struct.unpack('<I', d.read(16, 2048)[158:162])[0], ''); return sorted(out)
def folder(ds, lba):
    c = [p for l, p in ds if l < lba]; return c[-1] if c else ''
if __name__ == '__main__':
    d = Disc(); (ROOT/'work/source/files').mkdir(parents=True, exist_ok=True); EXE.write_bytes(d.read(28, 995328))
    ds = dirs(); es = entries()
    seen = set(); lines = []
    for e in es:
        k = folder(ds, e['lba']); h = ''
        if not e['xa']:
            b = d.read(e['lba'], e['size']); h = b[:16].hex(' ')
            (ROOT/f"work/source/files/{e['idx']:04d}.bin").write_bytes(b)
        lines.append(f"{e['idx']:4d} {e['lba']:6d} {e['size']:8d} {k:32s} {h}")
    (ROOT/'work/source/files.txt').write_text('\n'.join(lines))
    print(len(es), 'entries;', len({e['lba'] for e in es}), 'unique')
