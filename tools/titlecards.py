"""Draw the English top line of the 8 chapter title cards (files 1739-1746, 256x48, 16 greys).
py -3.11 titlecards.py   -> work/translation/en/cards/<file>.png (the build reads these, so it needs no fonts)"""
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from disc import ROOT
import tim
CARDS = {1739: 'Blazing Flame', 1740: 'The Door of the Heart', 1741: 'For My Beloved Mother', 1742: 'Destiny of Blood',
         1743: 'A Dream Beyond Generations', 1744: 'The Test of Full Mastery', 1745: 'Darkness of Memory', 1746: 'The Sorrowful Doll'}
OUT = ROOT/'work/translation/en/cards'; RULE = 21      # rows above the rule line are redrawn, the rest is untouched
FONT = 'C:/Windows/Fonts/timesbi.ttf'
def original(i): return next(tim.tims((ROOT/f'work/source/files/{i}.bin').read_bytes()))
def index(t): p = t['pix']; return np.stack([p & 15, p >> 4], -1).reshape(p.shape[0], -1)
def draw(i):
    a = index(original(i)).copy(); a[:RULE] = 15; f = ImageFont.truetype(FONT, 17); s = 4
    big = Image.new('L', (256*s, RULE*s), 255); F = ImageFont.truetype(FONT, 17*s); d = ImageDraw.Draw(big)
    d.text((128*s, 15*s), CARDS[i], font=F, fill=0, anchor='ms'); g = np.asarray(big.resize((256, RULE), Image.BOX)).astype(int)
    a[:RULE] = np.clip((g+8)//17, 0, 15); return a
if __name__ == '__main__':
    OUT.mkdir(parents=True, exist_ok=True); S = Image.new('L', (1032, 4*102), 90)
    for k, i in enumerate(CARDS):
        im = Image.fromarray((draw(i)*17).astype('u1')); im.save(OUT/f'{i}.png'); S.paste(im.resize((512, 96)), (k % 2*516, k//2*102))
    import sys; len(sys.argv) > 1 and S.save(sys.argv[1])
