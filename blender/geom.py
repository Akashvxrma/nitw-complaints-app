"""2D helpers. Layout metres: x east, y north. Every ring is stored so that its right-hand normal points out of the building."""
import json
import math
from pathlib import Path

DATA = Path(__file__).parent.parent / "packages/shared/data/hostels"


def cross(a, b):
    return a[0] * b[1] - a[1] * b[0]


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1]


def sub(a, b):
    return (a[0] - b[0], a[1] - b[1])


def area(ring):
    return sum(cross(a, b) for a, b in zip(ring, ring[1:] + ring[:1])) / 2


def wound(ring, ccw):
    """`ring` in the given winding, without the vertices that lie on a straight line."""
    pts = [tuple(p) for p in ring]
    pts = pts if (area(pts) > 0) == ccw else pts[::-1]
    keep = []
    for i, p in enumerate(pts):
        a, b = pts[i - 1], pts[(i + 1) % len(pts)]
        if abs(cross(sub(p, a), sub(b, a))) / math.dist(a, b) > 0.05:
            keep.append(p)
    return keep


def offset(ring, d):
    """Mitred offset, positive out of the building."""
    out = []
    for i, p in enumerate(ring):
        n1, n2 = Edge(ring[i - 1], p).n, Edge(p, ring[(i + 1) % len(ring)]).n
        k = d / max(1 + dot(n1, n2), 0.35)
        out.append((p[0] + (n1[0] + n2[0]) * k, p[1] + (n1[1] + n2[1]) * k))
    return out


def inside(pt, ring):
    x, y = pt
    hit = False
    for (x1, y1), (x2, y2) in zip(ring, ring[1:] + ring[:1]):
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            hit = not hit
    return hit


def centroid(ring):
    return (sum(p[0] for p in ring) / len(ring), sum(p[1] for p in ring) / len(ring))


class Edge:
    """One wall. `at(s, t)`: s metres along it, t metres out of the building."""

    def __init__(self, p, q, ring=0, index=0):
        self.p, self.q, self.ring, self.index = p, q, ring, index
        self.length = math.dist(p, q)
        self.u = ((q[0] - p[0]) / self.length, (q[1] - p[1]) / self.length)
        self.n = (self.u[1], -self.u[0])
        self.mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)

    def at(self, s, t=0.0):
        return (self.p[0] + self.u[0] * s + self.n[0] * t, self.p[1] + self.u[1] * s + self.n[1] * t)

    def local(self, pt):
        d = sub(pt, self.p)
        return dot(d, self.u), dot(d, self.n)

    def distance(self, pt):
        s, _ = self.local(pt)
        return math.dist(pt, self.at(min(max(s, 0), self.length)))


class Layout:
    def __init__(self, code):
        raw = json.loads((DATA / f"{code}.json").read_text())
        self.code, self.levels, self.height = code, raw["levels"], raw["floorHeightM"]
        self.plans, self.parts = raw["plans"], raw["parts"]
        self.outline = wound(raw["outline"], True)
        self.rings = [self.outline] + [wound(c, False) for c in raw["courtyards"]]
        self.edges = [Edge(p, q, r, i) for r, ring in enumerate(self.rings)
                      for i, (p, q) in enumerate(zip(ring, ring[1:] + ring[:1]))]
        self.roof = self.levels * self.height

    def plan_of(self, floor):
        return next(p for p in self.plans if floor in p["floors"])

    def solid(self, pt):
        return inside(pt, self.outline) and not any(inside(pt, c) for c in self.rings[1:])

    def clearance(self, pt):
        return min(e.distance(pt) for e in self.edges)

    def block(self, pt):
        """1.8K splits at x = 0 (A west, B east); Mega goes to the nearest part centre."""
        if self.code == "k18":
            return "A" if pt[0] < 0 else "B"
        return min(self.parts, key=lambda p: math.dist(p["centre"], pt))["code"]

    def spans(self, edge):
        """[(s0, s1, block)]: the edge cut where the block changes."""
        n = max(int(edge.length / 0.1), 1)
        cuts, last = [0.0], self.block(edge.at(edge.length * 0.5 / n))
        owners = [last]
        for i in range(1, n):
            here = self.block(edge.at(edge.length * (i + 0.5) / n))
            if here != last:
                cuts.append(edge.length * i / n)
                owners.append(here)
                last = here
        return list(zip(cuts, cuts[1:] + [edge.length], owners))
