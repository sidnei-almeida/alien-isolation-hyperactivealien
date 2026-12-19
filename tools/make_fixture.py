#!/usr/bin/env python3
"""Synthetic test data for the installer self-tests (no game data involved).

    make_fixture.py DIR

Creates DIR/van/<LEVEL> (fake originals), DIR/pat/<LEVEL> (fake patched files: in-place edits, an appended tail,
one level without a tail), DIR/old/<LEVEL> (an older version of the mod with other edits and tails) and DIR/kit/
(install.sh, install.ps1 and patches/ made from those files by make_patches.py, first the older version, then the
current one with --keep), the same layout as a clone of this repository. LEVEL_E is retired: the older version
changed it, the current one leaves it original.
"""
import os, random, shutil, subprocess, sys

TOOLS = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(TOOLS)
LEVELS = (('LEVEL_A', 300000, 5000), ('LEVEL_B', 120000, 0), ('LEVEL_C', 80000, 64), ('LEVEL_D', 50000, 10),
          ('LEVEL_E', 60000, 32))
RETIRED = ('LEVEL_E',)

def patched(rnd, v, tail):
    p = bytearray(v)
    for _ in range(6):
        o = rnd.randrange(0, len(v) - 8); n = rnd.randint(1, 8)
        p[o:o+n] = bytes(b ^ 0x5a for b in p[o:o+n])
    return p + bytes(rnd.getrandbits(8) for _ in range(tail))

def make_patches(*args):
    subprocess.run([sys.executable, '-I', os.path.join(TOOLS, 'make_patches.py'), *args], check=True, stdout=subprocess.DEVNULL)

def main():
    t = sys.argv[1]; rnd = random.Random(7)
    for sub in ('van', 'pat', 'old', 'kit'): os.makedirs(os.path.join(t, sub), exist_ok=True)
    cur, old = [], []
    for level, size, tail in LEVELS:
        v = bytearray(rnd.getrandbits(8) for _ in range(size))
        files = {'van': v, 'pat': v if level in RETIRED else patched(rnd, v, tail), 'old': patched(rnd, v, tail // 2 + 4)}
        for sub, data in files.items(): open(os.path.join(t, sub, level), 'wb').write(data)
        cur += [level, os.path.join(t, 'van', level), os.path.join(t, 'pat', level)]
        old += [level, os.path.join(t, 'van', level), os.path.join(t, 'old', level)]
    previous = os.path.join(t, 'previous-patches')
    make_patches(previous, *old)
    make_patches('--keep', previous, os.path.join(t, 'kit', 'patches'), *cur)
    shutil.rmtree(previous)
    for f in ('install.sh', 'install.ps1'): shutil.copy(os.path.join(ROOT, f), os.path.join(t, 'kit', f))

if __name__ == '__main__':
    main()
