"""Show the chapter title cards in the game.  py -3.11 cards.py SHEET.png [ROW ...]
Needs checkpoint 6.  Same trick as sweep.py: the scene loader state (29) is sent to the title card routine (state 32)
with the story number ROW.  Frames go to captures/cards."""
import io, struct, sys
from PIL import Image
import sweep
from play import sheet, D
from sweep import Emu, bridge, duck
T0 = 0x801FE7E0; OUT = D/'captures/cards'
if __name__ == '__main__':
    out, rows = sweep.ARGS[0], list(map(int, sweep.ARGS[1:])) or range(8); OUT.mkdir(parents=True, exist_ok=True); S = []
    with Emu() as e:
        for r in rows:
            duck.change_state(e.h, 'load', 6)
            e.write(T0, struct.pack('<4I', 0x24020000 | r, 0xA6020030, 2 << 26 | (0x801023D4 & 0xFFFFFFF) >> 2, 0)); e.write(0x80197694+29*4, struct.pack('<I', T0))
            bridge.tap(e.h, 32); duck.play(e.h, [([], 300), ([ord(duck.BUTTONS['circle'])], 100)]); duck.freeze(e.h); F = []
            for _ in range(3): e.burst(8, F.append)
            ims = [Image.open(io.BytesIO(b)).convert('RGB') for b in F]
            k = max(range(len(ims)), key=lambda i: sum(ims[i].convert('L').histogram()[128:])); ims[k].save(OUT/f'{r}.png')
            S.append((f'{r}: frame {k} of {len(F)} {ims[k].size}', ims[k])); print(S[-1][0], flush=True)
    sheet(S, out)
