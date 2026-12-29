"""Put the English from work/translation/en/batches/*.txt into the json working files.
Batch syntax:  '@ 0721' (file) then 'ROW text'; exe/overlay use '@ exe' / '@ 2614' and 'HEXOFFSET text'.
Rows never shown (internal titles) and blank rows become ''.  Rows whose Japanese equals an
already translated row in the SAME kind of scene (e.g. 12YO2NO3) are filled from it.
Icons are written {8}..{f}."""
import json, re, sys
from pathlib import Path
T = Path(__file__).resolve().parent.parent/'work/translation/en'
JP = re.compile('[\u3040-\u30ff\u4e00-\u9fff]')
# byte runs that decode as Japanese by accident (no string pointer refers to them)
NOISE = set('exe:ab720 exe:ab778 exe:aee84 exe:aeea0 exe:aeef4 exe:aeef8 exe:b039c exe:b0768 exe:aef5c 2613:02d4 2621:04a0 2621:04a8 2621:04b0'.split())
def load(n): return json.loads((T/n).read_text('utf-8'))
def save(n, r): (T/n).write_text('[\n' + ',\n'.join(json.dumps(x, ensure_ascii=False) for x in r) + '\n]\n', 'utf-8')
def main():
    tr = {}
    for f in sorted((T/'batches').glob('*.txt')):
        cur = None
        for n, l in enumerate(f.read_text('utf-8').splitlines(), 1):
            if not l.strip() or l.startswith('#'): continue
            if l.startswith('@'): cur = l[1:].split()[0]; continue
            m = re.match(r'(\w+)(?: (.*))?$', l); k = m.group(1); v = m.group(2) or ''
            i = f'{cur}:{int(k):03d}' if cur < '2612' else f'{cur}:{k}'
            if i in tr: sys.exit(f'{f.name}:{n} duplicate {i}')
            tr[i] = re.sub(r'\{([89a-f])\}', lambda q: chr(int(q[1], 16)), v)
    used = set(); todo = []
    for name in ('script.json', 'exe.json', 'overlay.json'):
        R = load(name); pool = {}
        for r in R:
            r.pop('en', None)
            if r['id'] in tr:
                r['en'] = tr[r['id']]; used.add(r['id'])
                if 'scene' in r: pool.setdefault((r['scene'].split('/')[-1], r['jp']), r['en'])
        for r in R:
            if 'en' in r or r['id'] in NOISE: continue
            if name == 'script.json':
                row = int(r['id'][5:]); k = (r['scene'].split('/')[-1], r['jp'])
                if r['id'][:4] == '0021': continue           # staff roll: already English
                if not r['jp'].strip('\u3000 ') or row < 2: r['en'] = ''
                elif k in pool: r['en'] = pool[k]
                else: todo.append(r['id'])
            else: todo.append(r['id'])
        save(name, R)
        print(name, sum('en' in r for r in R), '/', len(R))
    print('unknown ids:', sorted(set(tr) - used)); print('missing', len(todo), ' '.join(todo[:400]))
if __name__ == '__main__': main()
