"""English 1bpp font. Glyph text format: '@ C yoffset [adv=n]' then rows of #/.
Cells are 12 rows; row 0 is drawn ROW_SHIFT pixels below the tile top.
Code 0x60 is the music note. 0x08-0x0F are the game's button icons (one 16 px tile each)."""
from pathlib import Path
SRC = Path(__file__).resolve().parent/'fonts/ab_latin.txt'
ROWS = 12; SPACE_AFTER = 1
NOTE = '\x60'
def load():
    g = {}; cur = None
    for line in SRC.read_text(encoding='utf-8').splitlines():
        if line.startswith('@'):
            p = line.split(); c = {'space': ' ', 'note': NOTE}.get(p[1], p[1])
            adv = next((int(x[4:]) for x in p[3:] if x.startswith('adv=')), None)
            cur = g[c] = dict(y=int(p[2]), adv=adv, rows=[])
        elif cur is not None and line.strip() and set(line.strip()) <= {'#', '.'}: cur['rows'].append(line.strip())
    out = {}
    for c, d in g.items():
        w = max([len(r) for r in d['rows']], default=0)
        bits = [0]*ROWS
        for i, r in enumerate(d['rows']):
            if d['y']+i < ROWS: bits[d['y']+i] = int(r.replace('.', '0').replace('#', '1').ljust(8, '0')[:8], 2)
        out[c] = (d['adv'] if d['adv'] is not None else w+SPACE_AFTER, bits, w)
    return out
FONT = load()
def norm(s): return s.replace('♪', NOTE)
def segments(s):
    """[(text)|(icon int)] in order."""
    out = []; t = ''
    for c in norm(s):
        if 8 <= ord(c) <= 15:
            if t: out.append(t); t = ''
            out.append(ord(c))
        else: t += c
    if t: out.append(t)
    return out
def width(t):
    """Pixel width of plain text (no icons)."""
    if not t: return 0
    return sum(FONT[c][0] for c in norm(t)) - 1
def tiles(s): return sum(1 if isinstance(x, int) else (width(x)+15)//16 for x in segments(s))
