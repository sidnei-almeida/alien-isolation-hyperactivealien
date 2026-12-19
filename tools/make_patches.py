#!/usr/bin/env python3
"""Turn (vanilla, patched) COMMANDS.PAK pairs into the installer's patch files.

    make_patches.py [--keep PREVIOUS_DIR] OUT_DIR LEVEL VANILLA_PAK PATCHED_PAK [LEVEL VANILLA_PAK PATCHED_PAK ...]

Writes OUT_DIR/manifest.tsv, OUT_DIR/<LEVEL>.edits (offset, original bytes, new bytes; inside the
original file) and OUT_DIR/<LEVEL>.tail (bytes appended after the original end of file, if any).
The patched file must start with the vanilla file, apart from the edited bytes.

--keep: the patches being replaced. Their patched files go into OUT_DIR/history.tsv, so the installers can
recognise an older install, and every byte they edited stays covered by the new .edits (as "original original"
where this version leaves it alone), so writing the original bytes back always restores the vanilla file.
"""
import hashlib, os, sys

def sha(b): return hashlib.sha256(b).hexdigest()

def runs(a, b):
    i, n = 0, len(a)
    while i < n:
        if a[i] != b[i]:
            j = i
            while j < n and a[j] != b[j]: j += 1
            yield i, a[i:j], b[i:j]
            i = j
        else:
            i += 1

def rows_of(path):
    if not os.path.exists(path): return []
    return [l.rstrip('\n').split('\t') for l in open(path) if l.strip() and not l.startswith('#')]

def covered(path):
    """Byte offsets an .edits file touches."""
    r = set()
    if os.path.exists(path):
        for line in open(path):
            if line.strip() and not line.startswith('#'):
                off, a, _ = line.split(); r.update(range(int(off), int(off) + len(a) // 2))
    return r

def main():
    args = sys.argv[1:]
    keep = None
    if args[:1] == ['--keep']: keep, args = args[1], args[2:]
    if len(args) < 4 or (len(args) - 1) % 3: sys.exit(__doc__)
    out, rest = args[0], args[1:]
    prev = {r[0]: r for r in rows_of(os.path.join(keep, 'manifest.tsv'))} if keep else {}
    prev_hist = rows_of(os.path.join(keep, 'history.tsv')) if keep else []
    os.makedirs(out, exist_ok=True)
    rows = []; hist = []
    for i in range(0, len(rest), 3):
        level, vp, pp = rest[i:i+3]
        v, p = open(vp, 'rb').read(), open(pp, 'rb').read()
        assert len(p) >= len(v), level
        cover = {o + k for o, a, _ in runs(v, p[:len(v)]) for k in range(len(a))}
        old = prev.get(level)
        if old and old[2] == sha(v):   # same original file: keep restoring what older versions edited
            cover |= covered(os.path.join(keep, level + '.edits'))
            hist += [r for r in prev_hist if r[0] == level] + ([[level, old[3], old[4]]] if old[4] != sha(p) else [])
        edits = []
        for o in sorted(cover):
            if edits and edits[-1][0] + edits[-1][1] == o: edits[-1][1] += 1
            else: edits.append([o, 1])
        edits = [(o, v[o:o+n], p[o:o+n]) for o, n in edits]
        with open(os.path.join(out, level + '.edits'), 'w') as f:
            f.write(f'# {level}: offset original new (hex bytes); offsets are decimal\n')
            for off, a, b in edits: f.write(f'{off} {a.hex()} {b.hex()}\n')
        tail = p[len(v):]
        tp = os.path.join(out, level + '.tail')
        if tail:
            open(tp, 'wb').write(tail)
        elif os.path.exists(tp):
            os.remove(tp)
        # self-check: rebuild
        r = bytearray(v)
        for off, a, b in edits: r[off:off+len(b)] = b
        assert bytes(r) + tail == p
        rows.append((level, len(v), sha(v), len(p), sha(p)))
        print(f'{level}: {len(edits)} edits, {len(tail)} bytes appended')
    with open(os.path.join(out, 'manifest.tsv'), 'w') as f:
        f.write('# level\tvanilla_size\tvanilla_sha256\tpatched_size\tpatched_sha256\n')
        for r in rows: f.write('\t'.join(map(str, r)) + '\n')
    hp = os.path.join(out, 'history.tsv')
    current = {r[4] for r in rows}
    hist = [h for k, h in enumerate(hist) if h[2] not in current and h not in hist[:k]]
    if hist:
        with open(hp, 'w') as f:
            f.write('# older HyperActive Alien versions of these files (same original): level\tpatched_size\tpatched_sha256\n')
            for h in hist: f.write('\t'.join(h) + '\n')
    elif os.path.exists(hp):
        os.remove(hp)

if __name__ == '__main__':
    main()
