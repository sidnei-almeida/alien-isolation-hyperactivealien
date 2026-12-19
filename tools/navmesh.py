#!/usr/bin/env python3
"""Reads a level's Detour navmesh tile (WORLD/STATE_n/NAV_MESH) and measures room to manoeuvre.

    nm = NavMesh(path)
    nm.room(point, radius=12)   -> walkable area (m²) reachable within `radius` metres of walking
    nm.clearance(point)         -> distance (m) from the point to the nearest wall edge

Layout (CathodeLib NavigationMesh.cs): 8-byte prefix, dtMeshHeader ('VAND', version 7), vertices (3 floats),
polygons (36 bytes: firstLink, 6 vertex indices, 6 neighbour refs, vertex count, 3 pad, area), then links, detail
meshes and the BV tree, which aren't needed here. A neighbour ref of 0 is a wall.
"""
import heapq, math, struct

class NavMesh:
    def __init__(self, path):
        d = open(path, 'rb').read()
        assert d[8:12] == b'VAND', path
        (ver, _x, _y, _layer, _uid, polys, verts, _links, _dm, _dv, _dt, _bv, _om, om_base) = struct.unpack_from('<14i', d, 12)
        assert ver == 7
        o = 108
        self.v = [struct.unpack_from('<3f', d, o + 12 * i) for i in range(verts)]
        o += 12 * verts
        self.polys = []
        for i in range(min(polys, om_base)):   # polygons from om_base on are off-mesh connections
            b = o + 36 * i
            vi = struct.unpack_from('<6H', d, b + 4); ne = struct.unpack_from('<6H', d, b + 16); n = d[b + 28]
            self.polys.append((vi[:n], ne[:n]))
        self.cent = []; self.area = []
        for vi, _ in self.polys:
            pts = [self.v[k] for k in vi]
            self.cent.append(tuple(sum(p[j] for p in pts) / len(pts) for j in range(3)))
            a = 0.0
            for k in range(len(pts)):
                x1, _, z1 = pts[k]; x2, _, z2 = pts[(k + 1) % len(pts)]
                a += x1 * z2 - x2 * z1
            self.area.append(abs(a) / 2)
        # coarse grid for lookups
        self.grid = {}
        for i, c in enumerate(self.cent):
            self.grid.setdefault((int(c[0] // 4), int(c[2] // 4)), []).append(i)

    def _inside(self, i, x, z):
        pts = [self.v[k] for k in self.polys[i][0]]
        inside = False
        for k in range(len(pts)):
            x1, _, z1 = pts[k]; x2, _, z2 = pts[(k + 1) % len(pts)]
            if (z1 > z) != (z2 > z) and x < x1 + (z - z1) * (x2 - x1) / (z2 - z1):
                inside = not inside
        return inside

    def locate(self, p, max_dist=3.0, max_dy=2.5):
        """Polygon under point p (or the nearest one within max_dist), or None."""
        gx, gz = int(p[0] // 4), int(p[2] // 4); best = None
        for dx in (-1, 0, 1):
            for dz in (-1, 0, 1):
                for i in self.grid.get((gx + dx, gz + dz), ()):
                    c = self.cent[i]
                    if abs(c[1] - p[1]) > max_dy: continue
                    if self._inside(i, p[0], p[2]): return i
                    dd = math.hypot(c[0] - p[0], c[2] - p[2])
                    if dd <= max_dist and (best is None or dd < best[0]): best = (dd, i)
        return best[1] if best else None

    def room(self, p, radius=12.0):
        s = self.locate(p)
        if s is None: return None
        dist = {s: 0.0}; q = [(0.0, s)]; total = 0.0
        while q:
            dcur, i = heapq.heappop(q)
            if dcur > dist.get(i, 1e18): continue
            total += self.area[i]
            for ne in self.polys[i][1]:
                if ne == 0 or ne & 0x8000: continue
                j = ne - 1
                if j >= len(self.polys): continue
                nd = dcur + math.dist(self.cent[i], self.cent[j])
                if nd <= radius and nd < dist.get(j, 1e18):
                    dist[j] = nd; heapq.heappush(q, (nd, j))
        return total

    def clearance(self, p, search=8.0):
        s = self.locate(p)
        if s is None: return None
        best = search; seen = {s}; stack = [s]
        while stack:
            i = stack.pop()
            vi, ne = self.polys[i]
            for k in range(len(vi)):
                a = self.v[vi[k]]; b = self.v[vi[(k + 1) % len(vi)]]
                if ne[k] == 0:
                    best = min(best, _seg_dist(p, a, b))
                elif not ne[k] & 0x8000:
                    j = ne[k] - 1
                    if j < len(self.polys) and j not in seen and math.hypot(self.cent[j][0] - p[0], self.cent[j][2] - p[2]) < search:
                        seen.add(j); stack.append(j)
        return best

def _seg_dist(p, a, b):
    ax, az, bx, bz, px, pz = a[0], a[2], b[0], b[2], p[0], p[2]
    dx, dz = bx - ax, bz - az
    L = dx * dx + dz * dz
    t = 0 if L == 0 else max(0, min(1, ((px - ax) * dx + (pz - az) * dz) / L))
    return math.hypot(px - (ax + t * dx), pz - (az + t * dz))
