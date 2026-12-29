"""Boot the current build and capture the opening roll (file 0020) for sweepcheck.py."""
import json, subprocess, sys, time
import sweep
from sweep import Emu, D, OUT
from disc import ROOT
if __name__ == '__main__':
    duck = [sys.executable, str(D/'duck.py')]; subprocess.run(duck+['stop'], capture_output=True); time.sleep(1)
    cue = max((ROOT/'work/output').glob('*.cue'), key=lambda p: p.stat().st_mtime); subprocess.run(duck+['start', str(cue), '--debug'], capture_output=True, check=True)
    p = OUT/'9_00'; p.mkdir(parents=True, exist_ok=True); [f.unlink() for f in p.glob('*.png')]; n = [0]
    def sink(b): (p/f'{n[0]:03d}.png').write_bytes(b); n[0] += 1
    with Emu() as e:
        while n[0] < 440: e.burst(20, sink)
    (p/'info.json').write_text(json.dumps(dict(row=9, part=0, scripts=[20], states=[], frames=n[0]))); print('prologue', n[0])
