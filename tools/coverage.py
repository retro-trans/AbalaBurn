"""Translation coverage and in-game coverage.  py -3.11 coverage.py  -> docs/coverage.md
Translation numbers come from the working files, in-game numbers from sweepcheck.py (lines matched pixel by pixel)."""
import json
from collections import defaultdict
from disc import ROOT
import build
T = ROOT/'work/translation/en'; out = []; p = out.append
load = lambda n: json.loads((T/n).read_text('utf-8'))
S, X, O = load('script.json'), load('exe.json'), load('overlay.json')
sc = [r for r in S if r['id'][:4] != '0021']; en = lambda R: sum('en' in r for r in R)
p(f'# Coverage, version {build.VERSION}\n\nWritten by `tools/coverage.py`. Translation coverage and in-game coverage are separate numbers.\n')
p('## Translation\n\n| Text | Records | Translated | Left as they are |\n| --- | --- | --- | --- |')
p(f'| Cutscene scripts (109 files) | {len(sc)} | {en(sc)} | {len(sc)-en(sc)} |')
p(f'| Staff roll (file 0021) | {len(S)-len(sc)} | 0 | {len(S)-len(sc)}, already in English on the original disc |')
p(f'| Menus, items, help, memory card (executable) | {len(X)} | {en(X)} | {len(X)-en(X)}, not text or never shown |')
p(f'| Stage messages (8 overlays) | {len(O)} | {en(O)} | {len(O)-en(O)}, not text |')
p(f'| Chapter title cards (images) | 8 | {len(list((T/"cards").glob("*.png")))} | 0 |')
f = ROOT/'work/source/sweepcheck.json'
if f.exists():
    J = json.loads(f.read_text()); best = {}; scenes = 0
    for name, s in J.items():
        scenes += bool(s['lines'])
        for i, v in s['seen'].items(): best[i] = max(best.get(i, 0), v[0])
    # files with identical text count for each other (the game stores shared scenes once per story)
    rows = defaultdict(dict)
    for r in sc: rows[r['id'][:4]][r['id'][5:]] = r
    fam = defaultdict(list); [fam[tuple(r['jp'] for k, r in sorted(v.items()) if int(k) > 1)].append(n) for n, v in rows.items()]
    # never shown by the original disc either: both runs of each scene were compared frame by frame
    NEVER = {'1053:002', '1097:029', '1442:020'}; tot = seen = 0; miss = []
    for k, names in fam.items():
        for q, r in rows[names[0]].items():
            if int(q) < 2 or len((r.get('en') or '').strip()) < 2: continue
            tot += 1; ok = any(best.get(f'{n}:{q}', 0) >= .985 for n in names); seen += ok; ok or miss.append(f'{names[0]}:{q}')
    p(f'\n## Seen in the game\n\nCutscenes were played in the emulator with `sweep.py` and every line searched for in the captured frames.\n')
    p(f'- Distinct cutscene lines with text: {tot}\n- Matched on screen, pixel by pixel: {seen} ({100*seen/tot:.1f}%)\n- Scenes captured with text: {scenes}')
    if 0 < len(miss) <= 200:
        if set(miss) <= NEVER: p('- The rest are captions the original disc does not show either (scenes 2:10, 3:0 and 5:13, two runs each):')
        g = defaultdict(list); [g[m[:4]].append(m[5:]) for m in miss]
        p('- Not matched: ' + '; '.join(f'file {a} rows {", ".join(b[:40])}' for a, b in g.items()))
f = ROOT/'work/source/stagecheck.json'
if f.exists():
    J = json.loads(f.read_text()); t = sum(v['lines'] for v in J.values()); m = sum(len(v['missing']) for v in J.values())
    p(f'\nStages were loaded with `stage.py`, which pages every message through the real message box.\n')
    p(f'- Stages loaded: {len(J)} of 8\n- Stage, item, pickup and trap messages matched on screen: {t-m} of {t}')
p('\nMenus and other modes: see [playtest.md](playtest.md).')
(ROOT/'docs/coverage.md').write_text('\n'.join(out)+'\n', 'utf-8'); print('\n'.join(out))
