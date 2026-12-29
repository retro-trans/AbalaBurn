"""List script files and check that parse+build reproduces them."""
from concurrent.futures import ThreadPoolExecutor
from filetable import entries, folder, dirs, ROOT
from scriptfmt import parse, build
def load(x): return x, (ROOT/f"work/source/files/{x['idx']:04d}.bin").read_bytes()
def scripts():
    es = [x for x in entries() if not x['xa'] and x['idx'] < 2612]
    with ThreadPoolExecutor(16) as p:
        for x, b in p.map(load, es):
            s = parse(b)
            if s is None: continue
            try: t = [y.decode('cp932') for y in s]
            except UnicodeDecodeError: continue
            if t: yield x, b, t
if __name__ == '__main__':
    ds = dirs(); ok = bad = rows = 0; L = []
    for x, b, t in scripts():
        same = build([y.encode('cp932') for y in t]) == b
        ok += same; bad += not same; rows += len(t)
        L.append(f"{x['idx']} {folder(ds, x['lba'])[5:]} rows={len(t)} size={x['size']}{'' if same else ' MISMATCH'}")
    print('ok', ok, 'mismatch', bad, 'rows', rows); print('\n'.join(L))
