#!/usr/bin/env python3
"""World positions of entities in a level, composing composite-instance transforms up to the root.

    from world import World, pos
    w = World(pak)                    # pak2.Pak
    for path, comp, entity, type_guid, matrix in w.walk(): print(pos(matrix))

Transforms are stored as position (x, y, z) then rotation in degrees as yaw, pitch, roll (CathodeLib reads them
the same way). local = R * T, world = local * parent_world (row vectors), as CathodeLib composes them.
"""
import math, struct, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sg import sg

POSITION = sg('position')

def _quat_ypr(yaw, pitch, roll):
    # System.Numerics.Quaternion.CreateFromYawPitchRoll
    sr, cr = math.sin(roll / 2), math.cos(roll / 2)
    sp, cp = math.sin(pitch / 2), math.cos(pitch / 2)
    sy, cy = math.sin(yaw / 2), math.cos(yaw / 2)
    return (cy * sp * cr + sy * cp * sr, sy * cp * cr - cy * sp * sr, cy * cp * sr - sy * sp * cr, cy * cp * cr + sy * sp * sr)

def _mat_from(pos, rot):
    d = math.pi / 180
    x, y, z, w = _quat_ypr(rot[0] * d, rot[1] * d, rot[2] * d)   # stored as yaw, pitch, roll
    xx, yy, zz, xy, wz, xz, wy, yz, wx = x*x, y*y, z*z, x*y, w*z, x*z, w*y, y*z, w*x
    # System.Numerics.Matrix4x4.CreateFromQuaternion (row-vector convention), translation in row 4
    return [[1 - 2*(yy + zz), 2*(xy + wz), 2*(xz - wy), 0],
            [2*(xy - wz), 1 - 2*(zz + xx), 2*(yz + wx), 0],
            [2*(xz + wy), 2*(yz - wx), 1 - 2*(yy + xx), 0],
            [pos[0], pos[1], pos[2], 1]]

def _mul(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(4)) for j in range(4)] for i in range(4)]

IDENT = [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]]

class World:
    def __init__(self, pak):
        self.p = p = pak; d = p.d
        self.byg = {c['guid']: c for c in p.comps.values()}
        self.local = {}   # (composite guid, entity) -> matrix
        for c in p.comps.values():
            off, n = c['pairs'][2]
            for y in range(n):
                b = off * 4 + 12 * y
                eid = d[b:b+4]; po, pn = struct.unpack_from('<2I', d, b + 4)
                for k in range(pn):
                    name = d[po*4+8*k: po*4+8*k+4]
                    if name != POSITION: continue
                    vo = struct.unpack_from('<I', d, po*4+8*k+4)[0] * 4
                    vals = struct.unpack_from('<6f', d, vo + 4)
                    if all(math.isfinite(v) for v in vals):
                        self.local[(c['guid'], eid)] = _mat_from(vals[:3], vals[3:])
        self.children = {}
        instanced = set()
        for c in p.comps.values():
            kids = [(e, f) for e, f in p.funcs(c)]
            self.children[c['guid']] = kids
            for e, f in kids:
                if f in self.byg: instanced.add(f)
        self.roots = [g for g in self.byg if g not in instanced]

    def walk(self, root=None):
        """Yields (path tuple of composite guids, composite guid, entity, type guid, world matrix)."""
        stack = [((r,), r, IDENT) for r in (self.roots if root is None else [root])]
        while stack:
            path, cg, m = stack.pop()
            for e, f in self.children.get(cg, ()):
                wm = _mul(self.local.get((cg, e), IDENT), m)
                yield path, cg, e, f, wm
                if f in self.byg and len(path) < 40:
                    stack.append((path + (f,), f, wm))

def pos(m):
    return (m[3][0], m[3][1], m[3][2])
