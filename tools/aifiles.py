#!/usr/bin/env python3
"""The Alien's AI files: what changes in them, and their patches.

  BINARY_BEHAVIOR/_DIRECTORY_CONTENTS.BML   the behaviour tree, see behaviour.py (Nightmare only)
  ALIENCONFIGS/BACKSTAGEALERT.BML           comes down by itself after 60-120 s in the vents (the game: 200-400 s),
                                            and stays 5-30 m from you up there (the game: 5-35 m)
  ALIENCONFIGS/BACKSTAGEHOLD.BML, BACKSTAGEHOLD_MILD.BML
                                            killtrap_time 90 -> -1: a script is holding it in the vents, so no drop and
                                            no trap there. The game's own tree only reads it behind a debug switch.
  DIFFICULTYSETTINGS/IRON.BML               only on top of Bay's Overhaul: its Nightmare adds 5 m to how far from you the
                                            Alien searches; without that it is the game's own 0-21 m, then 0-16 m.

build.py calls build(). Patches (patches/ai.tsv lists them):
  <NAME>.edits                     same-size files: offset, original bytes, new bytes, like the levels
  <NAME>.moves + <NAME>.delta.gz   the tree, where everything moves: .moves says which original bytes went where
                                   (new offset, original offset, length). The unzipped .delta has one byte per byte of
                                   the new file: what to add to the original byte that moved there (mod 256), or the
                                   byte itself where nothing did. Every original byte moves somewhere, so subtracting
                                   gives the original back, and the patch holds none of the game's data.
"""
import gzip, hashlib, os, re, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import behaviour, bmlfile
from make_patches import runs, rows_of

def sha(b): return hashlib.sha256(b).hexdigest()

# ---- the changes ----------------------------------------------------------------------------------------------
def values(data):
    out = {}
    def walk(n):
        if n.text is not None and n.text.strip(): out.setdefault(n.name.decode(), []).append(n.text.decode())
        for k in n.kids: walk(k)
    walk(bmlfile.read(data)); return out

def checked(data, new, changes):
    before = values(data)
    for key, (old, _) in changes.items(): assert before.get(key) == [old], (key, before.get(key))
    assert values(new) == {k: ([changes[k][1]] if k in changes else v) for k, v in before.items()}, 'something else changed'
    return new

def overwrite(changes):
    """The old string is only used by this value, so it is overwritten and zero-padded."""
    def f(data):
        d = bytearray(data)
        for key, (old, new) in changes.items():
            assert sum(v.count(old) for v in values(data).values()) == 1, f'{old} is shared'
            at = [m.start() + 1 for m in re.finditer(b'\0' + old.encode() + b'\0', data)]
            assert len(at) == 1 and len(new) <= len(old), (key, at)
            d[at[0]: at[0] + len(old)] = new.encode().ljust(len(old), b'\0')
        return checked(data, bytes(d), changes)
    return f

def repoint(changes):
    """The string is shared: point this value at another one the file already has."""
    def f(data):
        d = bytearray(data); at, pool = {}, {}
        text = lambda o: data[o:data.index(b'\0', o)].decode('latin-1')
        for o, size, name, info in nodes(data):
            if info >> 8 & 1:
                p = o + 8 + 8 * (info & 0xff); s = struct.unpack_from('<I', data, p)[0]
                pool.setdefault(text(s), s); at.setdefault(text(name), []).append(p)
        for key, (_, new) in changes.items():
            assert len(at[key]) == 1, key
            struct.pack_into('<I', d, at[key][0], pool[new])
        return checked(data, bytes(d), changes)
    return f

R = 'near_target_exclusion_radius_'
FILES = (   # name, path, what it applies to (the game's own file, or Bay's Overhaul's), change
    ('BEHAVIOUR', 'DATA/BINARY_BEHAVIOR/_DIRECTORY_CONTENTS.BML', 'game', lambda d: behaviour.build(d)[0]),
    ('BACKSTAGEALERT', 'DATA/ALIENCONFIGS/BACKSTAGEALERT.BML', 'game', overwrite({
        'role_timeout_min': ('200', '60'), 'role_timeout_max': ('400', '120'), 'max_distance': ('35', '30')})),
    ('BACKSTAGEHOLD', 'DATA/ALIENCONFIGS/BACKSTAGEHOLD.BML', 'game', overwrite({'killtrap_time': ('90', '-1')})),
    ('BACKSTAGEHOLD_MILD', 'DATA/ALIENCONFIGS/BACKSTAGEHOLD_MILD.BML', 'game', overwrite({'killtrap_time': ('90', '-1')})),
    ('IRON', 'DATA/DIFFICULTYSETTINGS/IRON.BML', 'bays', repoint({
        R + 'first_stalk_min_modifier': ('2', '0'), R + 'first_stalk_max_modifier': ('5', '0'),
        R + 'subsequent_stalk_max_modifier': ('5', '0')})),
)

# ---- where the tree's bytes went ------------------------------------------------------------------------------
def nodes(d):
    """(offset, size, name offset, info) of every node, a parent before its children, in file order of the walk."""
    out = []
    def one(o):
        name, info = struct.unpack_from('<2I', d, o)
        size = 8 + 8 * (info & 0xff) + 4 * (info >> 8 & 1) + 4 * (info >> 9 & 1) + 4 * bool(info >> 11)
        out.append((o, size, name, info))
        if info >> 11:
            c = struct.unpack_from('<I', d, o + size - 4)[0]
            for _ in range(info >> 11): c = one(c)
        return o + size
    one(0x10); return out

def tree_moves(old, new):
    """[(new offset, original offset, length)]: the header, every node that is not ours, every string."""
    mine = []
    def mark(n, inside):
        inside = inside or behaviour.ours(n); mine.append(inside)
        for k in n.kids: mark(k, inside)
    mark(bmlfile.read(new), False)
    a, b = nodes(old), [n for n, m in zip(nodes(new), mine, strict=True) if not m]
    moves = [(0, 0, 16)] + [(y[0], x[0], x[1]) for x, y in zip(a, b, strict=True) if x[1] == y[1]]
    def pool(d, all_nodes):
        o = max(n[0] + n[1] for n in all_nodes) + 1; middle, end = struct.unpack_from('<2I', d, 8); r = {}
        while o < end:
            e = d.index(b'\0', o); r[o >= middle, d[o:e]] = o; o = e + 1
        return r, end
    (p, pe), (q, qe) = pool(old, a), pool(new, nodes(new))
    moves += [(q[k], o, len(k[1]) + 1) for k, o in p.items()]
    moves += [(min(q.values()) - 1, min(p.values()) - 1, 1), (qe, pe, 1)]
    return moves

def join(moves):
    out = []
    for n, o, l in sorted(moves):
        if out and out[-1][0] + out[-1][2] == n and out[-1][1] + out[-1][2] == o: out[-1][2] += l
        else: out.append([n, o, l])
    return [tuple(m) for m in out]

def delta(old, new, moves):
    d = bytearray(new); seen = bytearray(len(old))
    for n, o, l in moves:
        for k in range(l): d[n+k] = (new[n+k] - old[o+k]) & 255; seen[o+k] += 1
    assert seen == b'\1' * len(old), 'every original byte must move exactly once'
    return bytes(d)

def undelta(data, moves, d, size):
    out = bytearray(size)
    for n, o, l in moves:
        for k in range(l): out[o+k] = (data[n+k] - d[n+k]) & 255
    return bytes(out)

# ---- patches --------------------------------------------------------------------------------------------------
def numbers(path): return [tuple(map(int, l.split())) for l in open(path) if l.strip() and not l.startswith('#')]

def write(out, items):
    """items: (name, path, base, original, new, moves or None), or a finished ai.tsv row to keep as it is."""
    rows = []
    for item in items:
        if isinstance(item[3], str): rows.append(item); continue
        name, path, base, old, new, moves = item
        at = lambda ext: os.path.join(out, name + ext)
        if moves is None:
            assert len(old) == len(new), name
            with open(at('.edits'), 'w', newline='\n') as f:
                f.write(f'# {path}: offset original new (hex bytes); offsets are decimal\n')
                for o, a, b in runs(old, new): f.write(f'{o} {a.hex()} {b.hex()}\n')
        else:
            moves = join(moves); d = delta(old, new, moves)
            assert undelta(new, moves, d, len(old)) == old
            with open(at('.moves'), 'w', newline='\n') as f:
                f.write(f'# {path}: new_offset original_offset length\n')
                for m in moves: f.write('%d %d %d\n' % m)
            if not os.path.exists(at('.delta.gz')) or gzip.decompress(open(at('.delta.gz'), 'rb').read()) != d:
                open(at('.delta.gz'), 'wb').write(gzip.compress(d, 9, mtime=0))
        rows.append([name, path, base, str(len(old)), sha(old), str(len(new)), sha(new)])
        print(f'{name}: {path}, {len(old)} -> {len(new)} bytes')
    with open(os.path.join(out, 'ai.tsv'), 'w', newline='\n') as f:
        f.write('# name\tpath\tapplies_to\toriginal_size\toriginal_sha256\tpatched_size\tpatched_sha256\n')
        for r in rows: f.write('\t'.join(r) + '\n')

def original(row, data, patches):
    """The original of a file that has our patch, None if it is neither."""
    name, _, _, size, osha, _, psha = row
    if sha(data) == osha: return data
    if sha(data) != psha: return None
    at = os.path.join(patches, name)
    if os.path.exists(at + '.moves'):
        data = undelta(data, numbers(at + '.moves'), gzip.decompress(open(at + '.delta.gz', 'rb').read()), int(size))
    else:
        d = bytearray(data)
        for line in open(at + '.edits'):
            if not line.startswith('#'): o, a, _ = line.split(); a = bytes.fromhex(a); d[int(o):int(o)+len(a)] = a
        data = bytes(d)
    assert sha(data) == osha, name
    return data

def build(game, patches):
    rows = {r[0]: r for r in rows_of(os.path.join(patches, 'ai.tsv'))}; items = []
    for name, path, base, change in FILES:
        data = open(os.path.join(game, *path.split('/')), 'rb').read()
        old = original(rows[name], data, patches) if name in rows else data
        if old is None:
            if base == 'game': sys.exit(f'{path} is neither the original nor HyperActive Alien\'s')
            print(f'{name}: not Bay\'s Overhaul\'s file here, its patch is kept as it is'); items.append(rows[name]); continue
        new = change(old)
        items.append((name, path, base, old, new, tree_moves(old, new) if name == 'BEHAVIOUR' else None))
    write(patches, items)
