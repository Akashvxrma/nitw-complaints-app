"""Roof slab, parapets, stair and lift heads, water tanks, and the ground around the building."""
import math

from geom import Edge, centroid, inside, offset


def grown(poly, d):
    return offset(poly if Edge(poly[0], poly[1]).local(centroid(poly))[1] < 0 else poly[::-1], d)


def roofscape(shell, layout):
    """Roof slab, parapets, stair and lift heads, washroom towers and water tanks."""
    r, k18 = layout.roof, layout.code == "k18"
    wall, high = ("wall_coral", 1.1) if k18 else ("wall_white", .8)
    shell.flat(layout.rings, r, "roof")
    for ring in layout.rings:
        inner = offset(ring, -.22)
        n = len(ring)
        for i in range(n):
            j = (i + 1) % n
            edge = Edge(ring[i], ring[j])
            shell.rect(edge, 0, edge.length, r, r + high, 0, wall)
            shell.face([(*inner[j], r), (*inner[i], r), (*inner[i], r + high), (*inner[j], r + high)], wall)
            shell.face([(*p, r + high) for p in (ring[i], ring[j], inner[j], inner[i])], wall if k18 else "trim_blue")
            if not k18 and edge.length > 2:  # rail on the parapet
                shell.box(edge, .1, edge.length - .1, -.14, -.08, r + high + .42, r + high + .48, "metal_light", bottom=True)
                posts = max(round(edge.length / 2.5), 1)
                for p in range(posts + 1):
                    s = .1 + (edge.length - .2) * p / posts
                    shell.box(edge, s - .03, s + .03, -.14, -.08, r + high, r + high + .42, "metal_light", top=False)
    heads = []
    for slot in layout.plans[-1]["slots"]:
        rise = {"STAIRS": 3.0, "LIFT": 3.6, "WASHROOM": 2.3 if k18 else 0}.get(slot["kind"], 0)
        if not rise:
            continue
        poly = grown(slot["poly"], .3)
        heads.append(poly)
        cap = grown(slot["poly"], .5)
        shell.prism(poly, r, r + rise, wall, top=False)
        shell.prism(cap, r + rise, r + rise + .22, "pier_grey" if k18 else "trim_blue", bottom=True)
        if slot["kind"] == "STAIRS":
            face = min((Edge(p, q) for p, q in zip(poly, poly[1:] + poly[:1])), key=lambda e: math.dist(e.mid, (0, 0)))
            shell.rect(face, face.length / 2 - .5, face.length / 2 + .5, r, r + 2.1, .03, "metal_dark")
    tanks(shell, layout, heads)


def tanks(shell, layout, heads):
    """Groups of three water tanks near each washroom, wherever the roof has room."""
    placed, r = [], layout.roof
    for slot in layout.plans[-1]["slots"]:
        if slot["kind"] != "WASHROOM":
            continue
        c, near = centroid(slot["poly"]), 0
        for ring in range(1, 16):
            for step in range(12):
                p = (c[0] + ring * 1.1 * math.cos(step * math.pi / 6), c[1] + ring * 1.1 * math.sin(step * math.pi / 6))
                if near == 3 or not layout.solid(p) or layout.clearance(p) < 1.35 or any(math.dist(p, q) < 2.5 for q in placed):
                    continue
                if any(inside(p, h) or min(Edge(a, b).distance(p) for a, b in zip(h, h[1:] + h[:1])) < 1.4 for h in heads):
                    continue
                near += 1
                placed.append(p)
                circle = lambda rad: [(p[0] + rad * math.cos(t * math.pi / 6), p[1] + rad * math.sin(t * math.pi / 6)) for t in range(12)]
                shell.prism(circle(1.0), r, r + .3, "concrete")
                shell.prism(circle(.88), r + .3, r + 1.85, "tank_black", top=False)
                shell.prism(circle(.88), r + 1.85, r + 1.9, "tank_black", top=False)
                low, lid = circle(.88), circle(.3)
                for i in range(12):
                    j = (i + 1) % 12
                    shell.face([(*low[i], r + 1.9), (*low[j], r + 1.9), (*lid[j], r + 2.15), (*lid[i], r + 2.15)], "tank_black")
                shell.flat([lid], r + 2.15, "tank_black")


def ground(shell, layout):
    apron = offset(layout.outline, .9)
    apron = [p if math.dist(p, q) < 1.45 else tuple(b + (a - b) * 1.45 / math.dist(p, q) for a, b in zip(p, q))
             for p, q in zip(apron, layout.outline)]
    n = len(apron)
    for i in range(n):
        j = (i + 1) % n
        a, b, c, d = apron[i], apron[j], layout.outline[j], layout.outline[i]
        shell.face([(*a, 0), (*b, 0), (*b, .15), (*a, .15)], "paving")
        shell.face([(*a, .15), (*b, .15), (*c, .15), (*d, .15)], "paving")
    for ring in layout.rings[1:]:
        shell.flat([ring], .02, "grass" if layout.code == "k18" else "concrete")
