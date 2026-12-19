#!/usr/bin/env python3
"""How easy is it to get away from the Alien in a story stretch? Compares the mod's stretches with the game's own.

    python3 tools/escape.py [--game-dir DIR]

For sample points along each stretch (its triggers, checkpoints, markers and objectives, at least 2 m apart):
  hide    metres to the nearest hiding locker (inf: none on that floor)
  vent    metres to the nearest vent the player can crawl into
  alone   share of points with neither within 15 m
  room    walkable navmesh area (m²) within 12 m of walking
The game's own Alien areas have lockers close by; the stretches it never sends the Alien to mostly don't, even
where the space itself is no tighter. tools/hyperactive.py gives those stretches the shorter breather (TIGHT).
Reads the original files (COMMANDS.PAK.vanilla when present). Needs CATHODELIB_INFO_DAT (see tools/common.py).
"""
import argparse, collections, math, os, re, statistics, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import find_game
from navmesh import NavMesh
from pak2 import Pak
from world import World, pos
import names

STRETCHES = [  # level, story composite (folder or part name), label
    ('SCI_ANDROIDLAB', 'M11_PT01', 'mod   Mission 7 Seegson Synthetics'),
    ('SCI_HUB', 'M12_PT01', 'mod   Mission 8 San Cristobal transit'),
    ('HAB_SHOPPINGCENTRE', 'M12_PT03', 'mod   Mission 8 Galleria'),
    ('HAB_SHOPPINGCENTRE', 'M14_PT01', 'mod   Mission 10 Galleria'),
    ('TECH_HUB', 'M29_PT_04', 'mod   Mission 16 Lorenz SysTech lobby'),
    ('HAB_AIRPORT', 'M32_PT03', 'mod   Mission 17 Spaceflight terminal'),
    ('SCI_HOSPITALUPPER', 'M09_GET_INTO_HOSPITAL', 'game  Mission 5 hospital'),
    ('SCI_HOSPITALLOWER', 'M10_HOSPITAL_PLAYABLE', 'game  Mission 6 hospital'),
    ('TECH_HUB', 'M06_TRAVEL_TO_COMMS', 'game  Mission 3 Tech Hub'),
    ('TECH_COMMS', 'M07_INSIDE_COMMS', 'game  Mission 4 Comms'),
    ('TECH_RND', 'M14_MARLOW_INVESTIGATION', 'game  Mission 10 research labs'),
    ('ENG_TOWPLATFORM', 'M33_SHOWDOWN', 'game  Mission 18 tow platform'),
]
HIDE = re.compile(r'\\CONTROLS\\HIDING_CUPBOARD(_FREESTANDING)?$')
SAMPLE = re.compile(r'(?i)trigger|checkpoint|marker|objective')
NAMES = names.load()
name = lambda g: NAMES.get(g, '')

def load(game, level, cache={}):
    if level not in cache:
        world = os.path.join(game, 'DATA', 'ENV', 'PRODUCTION', level, 'WORLD')
        f = os.path.join(world, 'COMMANDS.PAK')
        w = World(Pak(f + '.vanilla' if os.path.exists(f + '.vanilla') else f))
        hides, vents, under = [], [], collections.defaultdict(list)
        for path, _, _, f, m in w.walk():
            if f in w.byg and HIDE.search(w.byg[f]['name']):
                if all(math.dist(pos(m), h) > 0.8 for h in hides): hides.append(pos(m))   # a locker nests its parts
            elif f not in w.byg and name(f) == 'Logic_Vent_Entrance':
                vents.append(pos(m))
            t = w.byg[f]['name'] if f in w.byg else name(f)
            if SAMPLE.search(t) and pos(m) != (0.0, 0.0, 0.0):
                for g in path: under[g].append(pos(m))
        navs = [NavMesh(os.path.join(world, s, 'NAV_MESH')) for s in sorted(os.listdir(world)) if s.startswith('STATE_')]
        cache[level] = (w, hides, vents, under, navs)
    return cache[level]

def nearest(p, pts, floor=3.5):
    return min((math.hypot(q[0] - p[0], q[2] - p[2]) for q in pts if abs(q[1] - p[1]) <= floor), default=math.inf)

def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0]); ap.add_argument('--game-dir')
    game = ap.parse_args().game_dir or find_game()
    print(f"{'stretch':40s} {'points':>6s} {'hide':>6s} {'vent':>6s} {'alone':>6s} {'room':>6s}")
    for level, story, label in STRETCHES:
        w, hides, vents, under, navs = load(game, level)
        comps = [c for c in w.byg.values() if c['name'].startswith('SCRIPT_STORYMISSION\\')
                 and ('\\' + story + '\\' in c['name'] or c['name'].endswith('\\' + story))]
        pts = []
        for p in (p for c in comps for p in under[c['guid']]):
            if all(math.dist(p, q) > 2 for q in pts): pts.append(p)
        if not pts: print(f'{label:40s} (not found)'); continue
        dh = [nearest(p, hides) for p in pts]; dv = [nearest(p, vents) for p in pts]
        alone = sum(1 for a, b in zip(dh, dv) if a > 15 and b > 15)
        rooms = max(([r for r in (nm.room(p) for p in pts) if r] for nm in navs), key=len)
        print(f'{label:40s} {len(pts):6d} {statistics.median(dh):6.1f} {statistics.median(dv):6.1f} '
              f'{100 * alone // len(pts):5d}% {statistics.median(rooms) if rooms else 0:6.0f}')

if __name__ == '__main__':
    main()
