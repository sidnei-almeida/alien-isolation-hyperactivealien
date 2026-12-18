#!/usr/bin/env python3
"""Checks that patches/ is well formed (no game files needed).

    python3 tools/check_patches.py [patches_dir]
"""
import os, re, sys

def main():
    d = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'patches')
    rows = [l.rstrip('\n').split('\t') for l in open(os.path.join(d, 'manifest.tsv')) if l.strip() and not l.startswith('#')]
    assert rows, 'empty manifest'
    seen = set()
    for r in rows:
        assert len(r) == 5, r
        level, vs, vh, ps, ph = r[0], int(r[1]), r[2], int(r[3]), r[4]
        assert re.fullmatch(r'[A-Z0-9_]+', level) and level not in seen, level
        seen.add(level)
        assert re.fullmatch(r'[0-9a-f]{64}', vh) and re.fullmatch(r'[0-9a-f]{64}', ph) and vh != ph, level
        assert ps >= vs > 0, level
        tail = os.path.join(d, level + '.tail')
        if ps > vs:
            assert os.path.getsize(tail) == ps - vs, f'{level}: tail size'
        else:
            assert not os.path.exists(tail), f'{level}: unexpected tail'
        end = -1; n = 0
        for line in open(os.path.join(d, level + '.edits')):
            if not line.strip() or line.startswith('#'): continue
            off, a, b = line.split()
            off = int(off); a = bytes.fromhex(a); b = bytes.fromhex(b)
            assert len(a) == len(b) > 0 and a != b, f'{level}: edit at {off}'
            assert off > end and off + len(a) <= vs, f'{level}: edit at {off} overlaps or is out of range'
            end = off + len(a) - 1; n += 1
        assert n > 0, f'{level}: no edits'
        print(f'{level}: {n} edits, {ps - vs} bytes appended')
    extra = {f.split('.')[0] for f in os.listdir(d) if f != 'manifest.tsv'} - seen
    assert not extra, f'files without a manifest entry: {extra}'
    print('patches OK')

if __name__ == '__main__':
    main()
