"""One storey cut open 1.2 m above the floor: a node per place, plus merged `slab`, `walls` and `fittings`."""
import math

from fittings import furnish
from geom import Edge, centroid, dot, inside, offset
from mesh import Mesh
from openings import SIZES, features, openings, walls_of

CUT, OUTER, INNER, TILE = 1.2, .25, .12, .05


def sides(slot):
    """The slot's sides as Edges whose normal points out of the slot."""
    poly = slot["poly"]
    poly = [tuple(p) for p in (poly if Edge(poly[0], poly[1]).local(centroid(poly))[1] < 0 else poly[::-1])]
    return [Edge(p, q) for p, q in zip(poly, poly[1:] + poly[:1])]


def door_side(layout, slots, slot):
    """The side that opens on to free floor: opposite the window for a room, else the side with the longest clear run."""
    windows = [h[0].n for h in walls_of(layout, slot, .7)[:1 if slot["kind"] == "ROOM" else 9]]
    best = None
    short = min(s.length for s in sides(slot)) + .1
    for side in sides(slot):
        if slot["kind"] == "STAIRS" and side.length > short or any(dot(side.n, n) > .9 for n in windows):
            continue
        run = 0.0
        while run < 3 and layout.solid(p := side.at(side.length / 2, run + .3)) and not any(
                inside(p, o["poly"]) for o in slots if o is not slot):
            run += .3
        score = run + (.7 if any(dot(side.n, n) < -.9 for n in windows) else 0) - .01 * math.dist(side.mid, (0, 0)) / 60
        if best is None or score > best[0]:
            best = (score, side, run)
    if best[2] < .6:
        print(f"WARNING {layout.code} {slot['block']}_{slot['slot']}: no free side for a door")
    return best[1]


def subtract(spans, cuts):
    for a, b in cuts:
        spans = [q for s, e in spans for q in ((s, min(e, a)), (max(s, b), e)) if q[1] - q[0] > .02]
    return spans


def partitions(walls, layout, slots, doors):
    """Inner walls: sides that share a line are merged, so neighbours have one wall and no overlapping faces."""
    lines = []
    for slot in slots:
        if slot["kind"] in ("WATER_POINT", "CORRIDOR") or slot["kind"] == "STAIRS" and len(slot["poly"]) != 4:
            continue
        for side in sides(slot):
            if any(abs(dot(side.n, e.n)) > .998 and e.local(side.mid)[1] > -.5 and e.distance(side.mid) < .5 for e in layout.edges):
                continue  # the outside wall is already there
            line = next((x for x in lines if abs(dot(x[0].u, side.u)) > .9995 and abs(x[0].local(side.mid)[1]) < .1
                         and abs(x[0].local(side.mid)[0]) < 60), None)
            if line is None:
                line = (side, [], [])
                lines.append(line)
            s0, s1 = sorted((line[0].local(side.p)[0], line[0].local(side.q)[0]))
            line[1].append((s0, s1))
            door = doors[id(slot)]
            if door and door[0].mid == side.mid:
                at = line[0].local(side.mid)[0]
                line[2].append((at - door[1] / 2, at + door[1] / 2))
    for edge, spans, cuts in lines:
        merged = []
        for s0, s1 in sorted(spans):
            if merged and s0 <= merged[-1][1] + .1:
                merged[-1] = (merged[-1][0], max(merged[-1][1], s1))
            else:
                merged.append((s0, s1))
        half = INNER / 2
        for s0, s1 in subtract([(a - half, b + half) for a, b in merged], cuts):
            walls.box(edge, s0, s1, -half, half, 0, CUT, "wall_inside", top="wall_cut")


def outer_walls(walls, layout, found, entrance):
    """Outside and courtyard walls with a low sill and a strip of glass at each window."""
    for ring in layout.rings:
        inner = offset(ring, -OUTER)
        edges = [e for e in layout.edges if layout.rings[e.ring] is ring]
        for i, edge in enumerate(edges):
            ends = (inner[i], inner[(i + 1) % len(ring)])
            cuts = sorted((s - SIZES[k][0] / 2, s + SIZES[k][0] / 2, k) for s, k in found[id(edge)] if k not in ("vent", "slit"))
            if edge is entrance:
                cuts = [c for c in cuts if abs(c[0] - edge.length / 2) > 3.5] + [(edge.length / 2 - 2, edge.length / 2 + 2, "door")]

            def block(s0, s1, z1, mat, top):
                back0 = ends[0] if s0 <= 0 else edge.at(s0, -OUTER)
                back1 = ends[1] if s1 >= edge.length else edge.at(s1, -OUTER)
                walls.prism([edge.at(s0), edge.at(s1), back1, back0], -.3, z1, mat, top=top)

            for s0, s1 in subtract([(0, edge.length)], [c[:2] for c in cuts]):
                block(s0, s1, CUT, "wall_outside", "wall_cut")
            for s0, s1, kind in cuts:
                block(s0, s1, 0 if kind == "door" else .7, "wall_outside", "wall_outside")
                if kind != "door":
                    walls.box(edge, s0, s1, -OUTER / 2 - .03, -OUTER / 2 + .03, .7, 1.12, "window_glass")


def build_storey(layout, index):
    plan = layout.plans[index]
    slots = plan["slots"]
    glass, striped, entrance = features(layout)
    found = openings(layout, plan, glass, striped)
    slab, walls, fittings = Mesh("slab"), Mesh("walls"), Mesh("fittings")
    slab.flat(layout.rings, 0, "slab")
    slab.flat(layout.rings, -.3, "slab", up=False)
    doors, meshes = {}, [slab, walls, fittings]
    for slot in slots:
        side = door_side(layout, slots, slot)
        width = {"ROOM": .95, "WASHROOM": 1.2, "LIFT": 1.2, "COMMON": 2.2, "OFFICE": 1.0, "STAIRS": side.length - .3}.get(slot["kind"], 0)
        doors[id(slot)] = (side, width) if width else None
        tile = Mesh(f"{slot['block']}_{slot['slot']}")
        tile.prism([tuple(p) for p in slot["poly"]], 0, TILE, f"place_{slot['kind'].lower()}")
        meshes.append(tile)
        furnish(fittings, slot, side, width, TILE, layout)
    partitions(walls, layout, slots, doors)
    outer_walls(walls, layout, found, entrance if plan["floors"] == [0] else None)
    return [m.build() for m in meshes]
