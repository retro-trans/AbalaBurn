"""Drive the private emulator and collect a contact sheet.
py -3.11 play.py OUT.png 'start wait:1500' 'down' ...   ('load:N' / 'save:N' / 'fast ...' accepted)"""
import json, subprocess, sys
from pathlib import Path
from PIL import Image, ImageDraw
D = Path(__file__).resolve().parent.parent/'work/emulator/duckstation'
def duck(*a):
    r = subprocess.run([sys.executable, str(D/'duck.py'), *a], capture_output=True, text=True, encoding='utf-8')
    if r.returncode: raise SystemExit(r.stdout+r.stderr)
    return json.loads(r.stdout.strip().splitlines()[-1])
def run(steps):
    ims = []
    for s in steps:
        if s.startswith('load:'): duck('load', s[5:])
        elif s.startswith('save:'): duck('save', s[5:]); continue
        elif s.startswith('fast '): duck('act', '--fast', *s[5:].split())
        else: duck('act', *s.split())
        ims.append((s, Image.open(D/'latest.png').convert('RGB')))
    return ims
def sheet(ims, out, cols=3):
    w, h = 320, 240; n = len(ims); c = min(cols, n); S = Image.new('RGB', (c*(w+4), -(-n//c)*(h+14)), (40, 40, 40)); g = ImageDraw.Draw(S)
    for i, (s, im) in enumerate(ims):
        x, y = i % c*(w+4), i//c*(h+14); S.paste(im.resize((w, h)) if im.size != (w, h) else im, (x, y+12)); g.text((x+2, y), f'{i}: {s}'[:52], fill=(255, 255, 0))
    S.save(out)
if __name__ == '__main__': sheet(run(sys.argv[2:]), sys.argv[1])
