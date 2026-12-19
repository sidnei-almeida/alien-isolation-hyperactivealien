#!/usr/bin/env python3
"""Checks that patches/ is well formed (no game files needed).

    python3 tools/check_patches.py [patches_dir]
"""
import os, re, sys

def main():
    d = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'patches')
    rows = [l.rstrip('\n').split('\t') for l in open(os.path.join(d, 'manifest.tsv')) if l.strip() and not l.startswith('#')]
    assert rows, 'empty manifest'
    seen = set(); current = {}
    for r in rows:
        assert len(r) == 5, r
        level, vs, vh, ps, ph = r[0], int(r[1]), r[2], int(r[3]), r[4]
        assert re.fullmatch(r'[A-Z0-9_]+', level) and level not in seen, level
        seen.add(level)
        assert re.fullmatch(r'[0-9a-f]{64}', vh) and re.fullmatch(r'[0-9a-f]{64}', ph), level
        retired = vh == ph   # left original by this version: there only to remove older ones
        assert ps >= vs > 0 and (ps == vs or not retired), level
        tail = os.path.join(d, level + '.tail')
        if ps > vs:
            assert os.path.getsize(tail) == ps - vs, f'{level}: tail size'
        else:
            assert not os.path.exists(tail), f'{level}: unexpected tail'
        end = -1; n = 0; changes = 0
        for line in open(os.path.join(d, level + '.edits')):
            if not line.strip() or line.startswith('#'): continue
            off, a, b = line.split()
            off = int(off); a = bytes.fromhex(a); b = bytes.fromhex(b)
            assert len(a) == len(b) > 0, f'{level}: edit at {off}'   # a == b: a byte only an older version edited
            assert off > end and off + len(a) <= vs, f'{level}: edit at {off} overlaps or is out of range'
            end = off + len(a) - 1; n += 1; changes += a != b
        if retired:
            assert changes == 0 and n > 0, f'{level}: a retired level only restores bytes older versions edited'
            print(f'{level}: retired, {n} edits that restore older versions')
        else:
            assert changes > 0, f'{level}: no edits'
            print(f'{level}: {n} edits, {ps - vs} bytes appended')
        current[level] = (vh, ph)
    hp = os.path.join(d, 'history.tsv')
    if os.path.exists(hp):
        hist = [l.rstrip('\n').split('\t') for l in open(hp) if l.strip() and not l.startswith('#')]
        for h in hist:
            assert len(h) == 3 and h[0] in current and int(h[1]) > 0 and re.fullmatch(r'[0-9a-f]{64}', h[2]), h
            assert h[2] not in current[h[0]], f'{h[0]}: history lists the current or the original file'
        assert len({h[2] for h in hist}) == len(hist), 'duplicate history rows'
        for level, (vh, ph) in current.items():
            assert vh != ph or any(h[0] == level for h in hist), f'{level}: retired without older versions'
        print(f'history: {len(hist)} older file(s) recognised')
    extra = {f.split('.')[0] for f in os.listdir(d) if f not in ('manifest.tsv', 'history.tsv')} - seen
    assert not extra, f'files without a manifest entry: {extra}'
    print('patches OK')

if __name__ == '__main__':
    main()
