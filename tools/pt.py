"""Playtest step: act, look, archive.  py -3.11 pt.py SHEET.png 'steps' 'steps => Stage | Screen | route' ...
Steps are those of play.py.  A step with '=>' also goes into the gallery of the newest run in work/playtests."""
import os, subprocess, sys
from pathlib import Path
import play
from build import VERSION, OUT, NAME
RUNS = play.D.parents[2]/'work/playtests'; GAL = Path(os.environ.get('RETRO_GALLERY') or Path.home()/'.claude/skills/playtest-retro-trans-game/scripts/gallery.py')
def build_id(): return f"{VERSION}-{(OUT/'build.id').read_text()[:8]}"
if __name__ == '__main__':
    run = max(RUNS.iterdir()); ims = []; bid = build_id()
    for s in sys.argv[2:]:
        steps, _, what = s.partition('=>'); ims += play.run([steps.strip()])
        if what:
            st, sc, ro = [x.strip() for x in what.split('|')]
            r = subprocess.run([sys.executable, str(GAL), str(run), 'add', str(play.D/'latest.png'), '--stage', st, '--screen', sc, '--build', bid, '--route', ro], capture_output=True, text=True)
            if r.returncode: raise SystemExit(r.stderr)
    play.sheet(ims, sys.argv[1])
