"""Find MIPS references in the exe. py xref.py call|data|imm <hex>"""
import sys, struct
from pathlib import Path
EXE = Path(__file__).resolve().parent.parent/'work/source/SLPS_012.80'
BASE = 0x800ECC78  # va = file offset + BASE
CODE_END = 0xaa800
def load(): return EXE.read_bytes()
def words(e, end=None): return struct.unpack('<%dI' % (len(e)//4), e[:len(e)//4*4])
def calls(e, target):
    j = 0x0C000000 | ((target >> 2) & 0x3FFFFFF)
    return [i*4+BASE for i, x in enumerate(words(e)) if x == j or x == (j ^ 0x04000000)]
def data(e, va, window=12):
    """lui/addiu-or-load pairs forming va, plus plain pointers."""
    w = words(e); out = []
    hi = ((va + 0x8000) >> 16) & 0xFFFF; lo = va & 0xFFFF
    for i, x in enumerate(w):
        if x == va: out.append(('ptr', i*4+BASE))
        if x >> 26 == 0x0F and x & 0xFFFF == hi:
            r = (x >> 16) & 31
            for k in range(1, window):
                if i+k >= len(w): break
                y = w[i+k]
                if y & 0xFFFF == lo and (y >> 21) & 31 == r and (y >> 26) in (9,8,13,32,33,35,36,37,40,41,43):
                    out.append(('code', (i+k)*4+BASE)); break
    return out
if __name__ == '__main__':
    e = load(); m, v = sys.argv[1], int(sys.argv[2], 16)
    if m == 'call': print([hex(x) for x in calls(e, v)])
    elif m == 'data': print([(k, hex(x)) for k, x in data(e, v)])
    else: print([hex(i*4+BASE) for i, x in enumerate(words(e)) if x == v])
