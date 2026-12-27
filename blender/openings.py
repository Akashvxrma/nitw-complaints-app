"""Which window goes where. Used by the facade and by the cut-open storeys, so both agree with the layout."""
from geom import centroid, cross, dot, sub

# kind: (width, sill, head) in metres above the floor
SIZES = {"room": (1.7, .85, 2.25), "common": (2.2, .85, 2.35), "vent": (.7, 1.75, 2.35), "stair": (2.0, .7, 2.3), "plain": (1.3, .95, 2.2), "slit": (2.4, 1.6, 2.2)}


def walls_of(layout, slot, reach):
    """[(edge, s0, s1, gap)] for the walls that the slot's sides stand against, the slot's own front (its first side) first."""
    poly, hits = slot["poly"], []
    for edge in layout.edges:
        for i, (a, b) in enumerate(zip(poly, poly[1:] + poly[:1])):
            side = sub(b, a)
            size = (side[0] ** 2 + side[1] ** 2) ** .5
            (sa, ta), (sb, tb) = edge.local(a), edge.local(b)
            if abs(cross(side, edge.u)) > .06 * size or not -reach <= (ta + tb) / 2 <= .1:
                continue
            s0, s1 = max(min(sa, sb), 0), min(max(sa, sb), edge.length)
            if s1 - s0 > size * .5:
                hits.append((i, (edge, s0, s1, -(ta + tb) / 2)))
    return [h for _, h in sorted(hits, key=lambda h: (h[0], h[1][3]))]


def blocked(layout, edge, s):
    """Another wall stands close in front of this spot."""
    return any(layout.solid(edge.at(s, t)) for t in (.8, 1.6, 2.4, 3.2))


def features(layout):
    """Glass bays, striped walls and the entrance: from the photos (docs/hostel-research.md); which side each is on is assumed."""
    glass, striped, entrance = [], set(), None
    outer = [e for e in layout.edges if e.ring == 0]
    if layout.code == "k18":
        for e in outer:
            if e.length > 20 and abs(e.mid[0]) < 10 and abs(e.n[1]) > .9:  # long front of the two central hexagons
                glass.append((e, e.length / 2 - 6.2, e.length / 2 + 6.2, 1.2))
                striped.add(id(e))
                entrance = e if e.mid[1] < 0 else entrance
            elif e.length > 55 and abs(e.n[0]) > .9:  # outer end of a wing, in front of its two lifts
                lifts = [s for p in layout.plans[:1] for s in p["slots"] if s["kind"] == "LIFT" and e.distance(centroid(s["poly"])) < 14]
                mid = sum(e.local(centroid(s["poly"]))[0] for s in lifts) / len(lifts)
                glass.append((e, mid - 3.9, mid + 3.9, 4.0))
            elif 9 < e.length < 12 and abs(e.mid[0]) > 50:  # washroom corners
                striped.add(id(e))
    else:
        for e in outer:
            if 11 < e.length < 13 and abs(e.mid[0] - 2.5) < 5 and abs(e.mid[1]) < 2:  # both faces of the link between blocks
                glass.append((e, .35, e.length - .35, 1.6))
                entrance = e if e.n[0] < 0 else entrance
            elif 4 < e.length < 6.2:
                striped.add(id(e))
    return glass, striped, entrance


def openings(layout, plan, glass, striped):
    """{id(edge): [(s_mid, kind)]} for one storey."""
    found = {id(e): [] for e in layout.edges}

    def free(edge, s, half, skip_glass=True):
        clear = half <= s <= edge.length - half
        clear = clear and all(abs(s - o) >= half + SIZES[k][0] / 2 + .25 for o, k in found[id(edge)])
        return clear and not (skip_glass and any(g is edge and a - half < s < b + half for g, a, b, _ in glass))

    for slot in plan["slots"]:
        kind = slot["kind"]
        if kind == "ROOM":
            for edge, s0, s1, _ in walls_of(layout, slot, .7)[:1]:
                if free(edge, (s0 + s1) / 2, .9):
                    found[id(edge)].append(((s0 + s1) / 2, "room"))
        elif kind in ("WASHROOM", "COMMON", "OFFICE"):
            what, step = ("vent", 1.5) if kind == "WASHROOM" else ("common", 3.2)
            for edge, s0, s1, _ in walls_of(layout, slot, .7):
                n = max(int((s1 - s0 - .6) / step), 1)
                for i in range(n):
                    s = s0 + (s1 - s0) * (i + .5) / n
                    if free(edge, s, SIZES[what][0] / 2 + .2):
                        found[id(edge)].append((s, what))
        elif kind == "STAIRS":
            c = centroid(slot["poly"])
            edge = min(layout.edges, key=lambda e: e.distance(c))
            if edge.distance(c) < 5.5 and free(edge, edge.local(c)[0], 1.1):
                found[id(edge)].append((edge.local(c)[0], "stair"))
    for edge in layout.edges:  # corridors and common space: plain windows where the photos show them but no room stands
        if id(edge) in striped:
            if layout.code == "mega" and free(edge, edge.length / 2, 1.5) and not blocked(layout, edge, edge.length / 2):
                found[id(edge)].append((edge.length / 2, "slit"))
            continue
        if edge.ring and edge.length < 7:
            continue
        n = int((edge.length - 1) / 3.6)
        for i in range(n):
            s = edge.length * (i + .5) / n
            if free(edge, s, .9) and not blocked(layout, edge, s):
                found[id(edge)].append((s, "plain"))
    return found
