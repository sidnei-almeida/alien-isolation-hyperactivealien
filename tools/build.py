#!/usr/bin/env python3
"""Rebuild patches/ from your own game files.

    python3 tools/build.py [--game-dir DIR] [--out DIR]

1. Reads each level's COMMANDS.PAK from the game. If HyperActive Alien is installed, the original is rebuilt in
   memory from the current patches first; any other content is refused (restore it with Steam's "Verify integrity").
2. Applies the changes: tools/m09.py (SCI_HOSPITALUPPER, nothing else), tools/m11.py (SCI_ANDROIDLAB only), then
   tools/hyperactive.py.
3. Checks every result with tools/validate.py.
4. Writes patches/ (manifest.tsv, history.tsv, *.edits, *.tail) with tools/make_patches.py, keeping older versions
   recognisable (history.tsv) and restorable (their edited bytes stay in *.edits).
5. Does the same for the Alien's AI files (ai.tsv), see tools/aifiles.py.

The game files themselves are never written. Needs CATHODELIB_INFO_DAT (see tools/common.py).
"""
import argparse, hashlib, os, shutil, subprocess, sys, tempfile

TOOLS = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS)
from common import find_game, level_pak
import aifiles

LEVELS = ['SCI_HOSPITALUPPER', 'SCI_ANDROIDLAB', 'SCI_HUB', 'HAB_SHOPPINGCENTRE', 'TECH_HUB', 'HAB_AIRPORT']
# Levels older versions changed and this one leaves original (Mission 8, San Cristobal: story characters and their
# conversations all over it). They stay in the manifest with patched = original, so the installers put back the
# original over an older version.
RETIRED = ['SCI_HUB']

def sha(b): return hashlib.sha256(b).hexdigest()

def manifest(path):
    rows = {}
    if os.path.exists(path):
        for line in open(path):
            if line.strip() and not line.startswith('#'):
                lv, vs, vh, ps, ph = line.rstrip('\n').split('\t')
                rows[lv] = (int(vs), vh, int(ps), ph)
    return rows

def original(level, data, rows, patches):
    if level not in rows:
        return data  # no previous patch to compare with: trust the file (validate.py still checks the result)
    vs, vh, ps, ph = rows[level]
    if sha(data) == vh: return data
    hist = os.path.join(patches, 'history.tsv')
    older = {l.split('\t')[2].strip() for l in open(hist) if l.startswith(level + '\t')} if os.path.exists(hist) else set()
    if sha(data) == ph or sha(data) in older:
        d = bytearray(data[:vs])
        for line in open(os.path.join(patches, level + '.edits')):
            if line.strip() and not line.startswith('#'):
                off, a, _ = line.split(); off = int(off); a = bytes.fromhex(a); d[off:off+len(a)] = a
        if sha(d) == vh: return bytes(d)
    sys.exit(f'{level}: COMMANDS.PAK is neither the original nor HyperActive Alien\'s; '
             'restore it with Steam > Verify integrity of game files')

def run(*args):
    r = subprocess.run([sys.executable, '-I', *args], capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit(f'failed: {" ".join(args)}\n{r.stdout}{r.stderr}')
    return r.stdout

def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--game-dir'); ap.add_argument('--out', default=os.path.join(ROOT, 'patches'))
    a = ap.parse_args()
    game = a.game_dir or find_game()
    rows = manifest(os.path.join(a.out, 'manifest.tsv'))
    work = tempfile.mkdtemp(prefix='hyperactive-build-')
    try:
        pairs = []
        for level in LEVELS:
            van = os.path.join(work, level + '.vanilla'); out = os.path.join(work, level + '.patched')
            open(van, 'wb').write(original(level, open(level_pak(level, game), 'rb').read(), rows, a.out))
            base = van
            if level in RETIRED:
                shutil.copyfile(van, out); print(f'{level}: retired, the original file')
                pairs += [level, van, out]; continue
            if level == 'SCI_HOSPITALUPPER':
                print(run(os.path.join(TOOLS, 'm09.py'), van, out), end='')
            else:
                if level == 'SCI_ANDROIDLAB':
                    base = os.path.join(work, level + '.m11')
                    shutil.copyfile(van, base); run(os.path.join(TOOLS, 'm11.py'), base, '--apply')
                print(run(os.path.join(TOOLS, 'hyperactive.py'), level, base, out), end='')
            print(f'{level}: {run(os.path.join(TOOLS, "validate.py"), van, out).strip()}')
            pairs += [level, van, out]
        keep = []
        if os.path.exists(os.path.join(a.out, 'manifest.tsv')):   # carry the versions being replaced
            shutil.copytree(a.out, os.path.join(work, 'previous')); keep = ['--keep', os.path.join(work, 'previous')]
        print(run(os.path.join(TOOLS, 'make_patches.py'), *keep, a.out, *pairs), end='')
        ai = os.path.join(a.out, 'ai.tsv'); ai_rows = open(ai).read() if os.path.exists(ai) else ''
        aifiles.build(game, a.out)
        new = manifest(os.path.join(a.out, 'manifest.tsv'))
        print('patches unchanged' if new == rows and open(ai).read() == ai_rows else f'patches written to {a.out}')
    finally:
        shutil.rmtree(work, ignore_errors=True)

if __name__ == '__main__':
    main()
