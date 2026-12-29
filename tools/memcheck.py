"""Is the font intact and the space between it and the stack untouched?  py -3.11 memcheck.py [label]
Prints the first differing font byte (should be none) and the lowest address the stack has written since the last clear."""
import sys, vwf
from sweep import Emu, ARGS
def check(e):
    fb = vwf.font_blob(); d = e.read(vwf.FONTA, 0x801FFF00-vwf.FONTA); bad = [i for i in range(len(fb)) if d[i] != fb[i]]
    end = len(fb); low = next((i for i in range(end+32, len(d)) if d[i]), len(d))      # skip 32 bytes: the jump tools put code there
    return f'font {"OK" if not bad else "CHANGED at "+hex(vwf.FONTA+bad[0])}, first non-zero byte above it {vwf.FONTA+low:#x}'
if __name__ == '__main__':
    with Emu() as e: print(' '.join(ARGS), check(e))
