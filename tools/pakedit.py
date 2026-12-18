# Add entities, parameters and links to a COMMANDS.PAK composite without a full re-serializer.
# New/grown tables are appended at the end of the file and the composite record is repointed;
# everything else in the file stays byte-identical. Tables keep the game's ordering rules:
# CONNECTIONS and PARAMETERS entries sorted by entity id, parameter refs sorted by name id,
# and composite instances kept contiguous in FUNCTIONS ([extra0, extra1) is their range).
import sys, struct, os, random, hashlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pak2 import Pak
from sg import sg
import pickle
EN = __import__('common').entity_names()

def pin(x):
    """'name' -> ShortGuid of the name; '#a1b2c3d4' -> guid as shown by our tools (big-endian display)."""
    if isinstance(x, bytes): return x
    if x.startswith('#'): return bytes.fromhex(x[1:])[::-1]
    return sg(x)

U = lambda b: struct.unpack('<I', b)[0]

class PakEdit:
    def __init__(s, path, seed='hyperactive-alien'):
        s.path = path; s.seed = seed; s.ctr = 0
        s.d = bytearray(open(path, 'rb').read())
        s.p = Pak(path)
        s.base = len(s.d)
        assert s.base % 4 == 0
        s.tail = bytearray()
        s.mods = {}   # rec -> dict(funcs, params, conns)
        s.used = set()
        for c in s.p.comps.values():
            for e, f in s.p.funcs(c): s.used.add(e)
            for k in (1, 2, 5):
                off, n = c['pairs'][k]
                for i in range(n): s.used.add(bytes(s.d[off*4+12*i: off*4+12*i+4]))

    # ---- lookup helpers
    def comp(s, name):
        r = [c for c in s.p.comps.values() if c['name'] == name]
        assert len(r) == 1, name
        return r[0]
    def ent(s, c, name):
        g = [k for k, v in EN.get(c['guid'], {}).items() if v == name]
        if len(g) > 1:
            off, n = c['pairs'][1]
            src = {bytes(s.d[off*4+12*i: off*4+12*i+4]) for i in range(n)}
            g = [x for x in g if x in src] or g
        assert len(g) == 1, (name, g)
        return g[0]
    def _rand4(s):
        s.ctr += 1
        return hashlib.sha1(f'{s.seed}/{s.ctr}'.encode()).digest()[:4]
    def new_guid(s):
        while True:
            g = s._rand4()
            if g not in s.used and U(g) not in (0, 0xffffffff):
                s.used.add(g); return g

    # ---- staged edits
    def _m(s, c):
        r = c['rec']
        if r not in s.mods:
            d = s.d
            funcs = s.p.funcs(c)
            params = {}
            off, n = c['pairs'][2]
            for i in range(n):
                b = off*4 + 12*i; po, pn = struct.unpack_from('<2I', d, b+4)
                params[bytes(d[b:b+4])] = ('old', po, pn)
            conns = {}
            off, n = c['pairs'][1]
            for i in range(n):
                b = off*4 + 12*i; po, pn = struct.unpack_from('<2I', d, b+4)
                conns[bytes(d[b:b+4])] = [bytes(d[po*4+16*k: po*4+16*k+16]) for k in range(pn)]
            s.mods[r] = dict(c=c, funcs=[(bytes(e), bytes(f)) for e, f in funcs], extra=list(c['extra']),
                             params=params, conns=conns, dirty_conns=set())
        return s.mods[r]

    def add_entity(s, c, func_guid, params=(), is_composite=True):
        m = s._m(c); g = s.new_guid()
        if is_composite:
            a, b = m['extra']
            if a == b and not any(f in s.p.byguid for e, f in m['funcs']):
                a = b = len(m['funcs'])
            m['funcs'].insert(b, (g, func_guid)); m['extra'] = [a, b+1]
        else:
            a, b = m['extra']
            m['funcs'].insert(a, (g, func_guid)); m['extra'] = [a+1, b+1] if b > a else [a+1, a+1]
        if params:
            m['params'][g] = ('new', sorted(((pin(k), v) for k, v in params), key=lambda t: U(t[0])))
        return g

    def add_link(s, c, src, srcpin, dst, dstpin):
        m = s._m(c)
        rec = s._rand4() + pin(srcpin) + pin(dstpin) + dst
        m['conns'].setdefault(src, []).append(rec)
        m['dirty_conns'].add(src)

    # ---- write
    def _alloc(s, data):
        off = s.base + len(s.tail)
        s.tail += data
        assert len(s.tail) % 4 == 0
        return off

    def commit(s, out_path=None):
        d = s.d
        for rec, m in s.mods.items():
            # FUNCTIONS
            ftab = b''.join(e + f for e, f in m['funcs'])
            foff = s._alloc(ftab)
            # PARAMETERS
            rows = []
            for e, v in m['params'].items():
                if v[0] == 'old': rows.append((e, v[1], v[2]))
                else:
                    refs = b''.join(k + struct.pack('<I', val) for k, val in v[1])
                    ro = s._alloc(refs); rows.append((e, ro//4, len(v[1])))
            rows.sort(key=lambda t: U(t[0]))
            poff = s._alloc(b''.join(e + struct.pack('<2I', o, n) for e, o, n in rows))
            # CONNECTIONS
            crows = []
            for e, links in m['conns'].items():
                if e in m['dirty_conns']:
                    lo = s._alloc(b''.join(links)); crows.append((e, lo//4, len(links)))
                else:
                    crows.append(None)  # placeholder, filled from the old table below
            old = {}
            off, n = m['c']['pairs'][1]
            for i in range(n):
                b = off*4 + 12*i; old[bytes(d[b:b+4])] = struct.unpack_from('<2I', d, b+4)
            rows2 = []
            for e, links in m['conns'].items():
                if e in m['dirty_conns']:
                    pass
                else:
                    rows2.append((e,) + tuple(old[e]))
            rows2 += [r for r in crows if r]
            rows2.sort(key=lambda t: U(t[0]))
            coff = s._alloc(b''.join(e + struct.pack('<2I', o, n) for e, o, n in rows2))
            # repoint the composite record
            def setpair(k, off, n):
                pos = rec + 20 + 8*(k-1)
                struct.pack_into('<2I', d, pos, off//4, n)
            setpair(1, coff, len(rows2))
            setpair(2, poff, len(rows))
            setpair(7, foff, len(m['funcs']))
            struct.pack_into('<2I', d, rec + 108, *m['extra'])
        out = out_path or s.path
        if out == s.path:
            with open(out, 'r+b') as f:
                f.seek(0); f.write(d); f.write(s.tail)
        else:
            with open(out, 'wb') as f:
                f.write(d); f.write(s.tail)
        return len(d) + len(s.tail)
