#!/usr/bin/env python3
"""Synthetic test data for the installer self-tests (no game data involved).

    make_fixture.py DIR

Creates DIR/van/<LEVEL> (fake originals), DIR/pat/<LEVEL> (fake patched files: in-place edits, an appended tail,
one level without a tail) and DIR/kit/ (install.sh, install.ps1 and patches/ made from those files by
make_patches.py), the same layout as a clone of this repository.
"""
import os, random, shutil, subprocess, sys

TOOLS = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(TOOLS)
LEVELS = (('LEVEL_A', 300000, 5000), ('LEVEL_B', 120000, 0), ('LEVEL_C', 80000, 64), ('LEVEL_D', 50000, 10))

def main():
    t = sys.argv[1]; rnd = random.Random(7)
    for sub in ('van', 'pat', 'kit'): os.makedirs(os.path.join(t, sub), exist_ok=True)
    args = []
    for level, size, tail in LEVELS:
        v = bytearray(rnd.getrandbits(8) for _ in range(size)); p = bytearray(v)
        for _ in range(6):
            o = rnd.randrange(0, size - 8); n = rnd.randint(1, 8)
            p[o:o+n] = bytes(b ^ 0x5a for b in p[o:o+n])
        p += bytes(rnd.getrandbits(8) for _ in range(tail))
        vp, pp = os.path.join(t, 'van', level), os.path.join(t, 'pat', level)
        open(vp, 'wb').write(v); open(pp, 'wb').write(p)
        args.append(f'{level}={vp}:{pp}')
    subprocess.run([sys.executable, '-I', os.path.join(TOOLS, 'make_patches.py'), os.path.join(t, 'kit', 'patches'), *args],
                   check=True, stdout=subprocess.DEVNULL)
    for f in ('install.sh', 'install.ps1'): shutil.copy(os.path.join(ROOT, f), os.path.join(t, 'kit', f))

if __name__ == '__main__':
    main()
