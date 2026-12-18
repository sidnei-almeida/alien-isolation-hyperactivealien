#!/usr/bin/env python3
"""Turn (vanilla, patched) COMMANDS.PAK pairs into the installer's patch files.

    make_patches.py OUT_DIR LEVEL VANILLA_PAK PATCHED_PAK [LEVEL VANILLA_PAK PATCHED_PAK ...]

Writes OUT_DIR/manifest.tsv, OUT_DIR/<LEVEL>.edits (offset, original bytes, new bytes; inside the
original file) and OUT_DIR/<LEVEL>.tail (bytes appended after the original end of file, if any).
The patched file must start with the vanilla file, apart from the edited bytes.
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

def main():
    out, rest = sys.argv[1], sys.argv[2:]
    if not rest or len(rest) % 3: sys.exit(__doc__)
    os.makedirs(out, exist_ok=True)
    rows = []
    for i in range(0, len(rest), 3):
        level, vp, pp = rest[i:i+3]
        v, p = open(vp, 'rb').read(), open(pp, 'rb').read()
        assert len(p) >= len(v), level
        edits = list(runs(v, p[:len(v)]))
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

if __name__ == '__main__':
    main()
