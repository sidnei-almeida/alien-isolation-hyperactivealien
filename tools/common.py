"""Shared paths and lookups for the HyperActive Alien tools.

Entity names are not stored in COMMANDS.PAK (only 4-byte ShortGuids are). They come from CathodeLib's
Resources/info.dat (https://github.com/MattFiler/CathodeLib, MIT). Point CATHODELIB_INFO_DAT at it once;
the parsed tables are cached in tools/.cache/.
"""
import gzip, os, pickle, re, struct, sys

TOOLS = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(TOOLS, '.cache')
from sg import sg

def find_game():
    """The Alien: Isolation folder: $AI_GAME_DIR, or the first Steam library that has AI.exe."""
    env = os.environ.get('AI_GAME_DIR')
    if env: return env
    home = os.path.expanduser('~')
    roots = [os.path.join(home, p) for p in ('.local/share/Steam', '.steam/steam', '.steam/root',
             '.var/app/com.valvesoftware.Steam/.local/share/Steam')]
    roots += [r'C:\Program Files (x86)\Steam']
    for root in roots:
        libs = [root]
        vdf = os.path.join(root, 'steamapps', 'libraryfolders.vdf')
        if os.path.exists(vdf):
            libs += re.findall(r'"path"\s+"(.+?)"', open(vdf, encoding='utf-8', errors='replace').read())
        for lib in libs:
            d = os.path.join(lib.replace('\\\\', '\\'), 'steamapps', 'common', 'Alien Isolation')
            if os.path.exists(os.path.join(d, 'AI.exe')): return d
    sys.exit('Alien: Isolation not found; set AI_GAME_DIR')

def level_pak(level, game=None):
    return os.path.join(game or find_game(), 'DATA', 'ENV', 'PRODUCTION', level, 'WORLD', 'COMMANDS.PAK')

def _info_dat():
    p = os.environ.get('CATHODELIB_INFO_DAT')
    if not p or not os.path.exists(p):
        sys.exit('Set CATHODELIB_INFO_DAT to CathodeLib/Resources/info.dat (https://github.com/MattFiler/CathodeLib)')
    return p

def _rstr(d, o):
    l = s = 0
    while True:
        b = d[o]; o += 1; l |= (b & 0x7f) << s; s += 7
        if b < 0x80: break
    return d[o:o+l].decode('utf8', 'replace'), o + l

def entity_names():
    """{composite guid: {entity guid: name}} from info.dat table 0 (ENTITY_NAMES)."""
    cache = os.path.join(CACHE, 'entnames.pkl')
    if os.path.exists(cache): return pickle.load(open(cache, 'rb'))
    d = gzip.decompress(open(_info_dat(), 'rb').read())
    n = struct.unpack_from('<i', d, 1)[0]; offs = struct.unpack_from(f'<{n}i', d, 5)
    o = offs[0]; cc = struct.unpack_from('<i', d, o)[0]; o += 4
    names = {}
    for _ in range(cc):
        cid = d[o:o+4]; ec = struct.unpack_from('<i', d, o+4)[0]; o += 8
        m = {}
        for _ in range(ec):
            eid = d[o:o+4]; o += 4
            s, o = _rstr(d, o); m[eid] = s
        names[cid] = m
    os.makedirs(CACHE, exist_ok=True); pickle.dump(names, open(cache, 'wb'))
    return names

def guid_names():
    """{ShortGuid: name} for parameter/pin/type names, from strings in AI.exe and info.dat."""
    cache = os.path.join(CACHE, 'names.pkl')
    if os.path.exists(cache): return pickle.load(open(cache, 'rb'))
    strs = set()
    for p in (os.path.join(find_game(), 'AI.exe'), _info_dat()):
        data = open(p, 'rb').read()
        if p.endswith('info.dat'): data = gzip.decompress(data)
        strs |= {m.group().decode() for m in re.finditer(rb'[A-Za-z_][A-Za-z0-9_]{1,60}', data)}
    nm = {sg(s): s for s in strs}
    os.makedirs(CACHE, exist_ok=True); pickle.dump(nm, open(cache, 'wb'))
    return nm
