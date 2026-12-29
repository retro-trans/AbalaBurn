"""Jump to any cutscene in the private emulator.  py -3.11 scene.py ROW PART OUT.png [frames] [step]
Needs checkpoint 6 (character select, Blood highlighted, see docs/debug_tools.md).  A trampoline in
free RAM forces the row and part each time the scene loader state (29) runs; the build is unaffected.
ROW = story 0-7, PART = 0-15.  Prints which script file the game loaded."""
import json, sys
from collections import defaultdict
from pathlib import Path
from play import duck, D, sheet
from PIL import Image
from scriptfmt import build
import font
T = json.loads((Path(__file__).parent.parent/'work/translation/en/script.json').read_text('utf-8'))
R = defaultdict(list)
for r in T: R[int(r['id'][:4])].append(r)
def blob(f): return build([font.norm(r['en']).encode('ascii') if 'en' in r and f != 21 else r['jp'].encode('cp932') for r in R[f]])
def rd(a, n): return bytes.fromhex(duck('debug', 'read', hex(a), str(n))['hex'].replace(' ', ''))
KEY = {blob(f)[:256]: f for f in R}
def which(b): return next((f for k, f in KEY.items() if b.startswith(k)), None)      # short scripts are under 256 bytes
def loaded():
    """script file of the running scene, found through the renderer's script pointer"""
    p = int.from_bytes(rd(0x801C2FE8, 4), 'little')
    return which(rd(p, 256)) if 0x80010000 <= p < 0x801FFF00 else None
def jump(row, part):
    import struct
    duck('load', '6'); T0 = 0x801FE7E0
    code = [0x24020000 | row, 0xA6020030, 0x24020000 | part, 0xA6020032, 2 << 26 | (0x801023A4 & 0xFFFFFFF) >> 2, 0]
    h = lambda *w: struct.pack('<%dI' % len(w), *w).hex()
    duck('debug', 'write', hex(T0), h(*code)); duck('debug', 'write', hex(0x80197694+29*4), h(T0)); duck('act', 'circle')
if __name__ == '__main__':
    row, part = int(sys.argv[1]), int(sys.argv[2]); n = int(sys.argv[4]) if len(sys.argv) > 4 else 9; st = sys.argv[5] if len(sys.argv) > 5 else '300'
    jump(row, part); ims = []
    duck('act', '--fast', 'wait:900')
    for i in range(n):
        duck('act', '--fast', f'wait:{st}'); ims.append((f'{row}:{part} +{i}', Image.open(D/'latest.png').convert('RGB')))
    print(row, part, 'script', loaded()); sheet(ims, sys.argv[3])
