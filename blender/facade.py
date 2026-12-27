"""The whole building: `shell` plus one `band_<block>_<floor>` per block and storey."""
import math

from geom import centroid
from mesh import Mesh
from openings import SIZES, features, openings
from roof import ground, roofscape

WHITE, CORAL, MAROON, GREY = "F1EFE8", "E8A88C", "8E2B32", "B9BCBE"
SKY, BLUE, PALE = "8FC1DC", "3F86B5", "EEF2F4"


def wall_colours(layout, floor, striped, red):
    """[(z0, z1, colour)] of one storey, and the colour of the ledge at its foot."""
    h = layout.height
    if layout.code == "k18":
        base = CORAL if floor < 3 else WHITE
        return ([(0, .9, base), (.9, 2.1, MAROON), (2.1, h, base)] if striped else [(0, h, base)]), GREY
    base = SKY if floor < 3 else PALE
    if striped:
        return [(0, 1.4, base), (1.4, 2.4, MAROON if red else BLUE), (2.4, h, base)], BLUE
    return [(0, .6, BLUE), (.6, h, base)], BLUE


def bands(layout, striped):
    made = {}
    stairs = [centroid(s["poly"]) for s in layout.plans[0]["slots"] if s["kind"] == "STAIRS"]
    bays = [e for e in layout.edges if id(e) in striped]
    red = {id(min(bays, key=lambda e: e.distance(c))) for c in stairs}  # Mega: a few maroon stair bays, as in the photos
    for floor in range(layout.levels):
        z = floor * layout.height
        for part in layout.parts:
            name = f"band_{part['code']}_{floor:02d}"
            made[part["code"], floor] = Mesh(name)
        for edge in layout.edges:
            colours, ledge = wall_colours(layout, floor, id(edge) in striped, id(edge) in red)
            for s0, s1, block in layout.spans(edge):
                band = made[block, floor]
                for z0, z1, colour in colours:
                    band.rect(edge, s0, s1, z + z0, z + z1, 0, band.name, colour)
                if floor and edge.length > 2:  # thin ledge at the slab line
                    a, b = z - .09, z + .09
                    lip = [edge.at(s0, 0), edge.at(s1, 0), edge.at(s1, .07), edge.at(s0, .07)]
                    band.rect(edge, s0, s1, a, b, .07, band.name, ledge)
                    band.flat([lip], b, band.name, ledge)
                    band.flat([lip], a, band.name, ledge, up=False)
    return made.values()


def window(shell, edge, s, z, kind, code):
    """Room windows sit in a projecting box with a grille; the others lie flat in a slim frame."""
    w, sill, head = SIZES[kind]
    a, b, z0, z1 = s - w / 2, s + w / 2, z + sill, z + head
    grilled = kind == "room"
    out, rim = (.34, .11) if grilled else (.08, .07)
    frame = "pier_grey" if code == "k18" else ("wall_white" if z < 3 * 3.5 - .1 else "trim_blue")
    ring = [(a, z0), (b, z0), (b, z1), (a, z1)]
    hole = [(a + rim, z0 + rim), (b - rim, z0 + rim), (b - rim, z1 - rim), (a + rim, z1 - rim)]
    back = .03
    for i in range(4):
        j = (i + 1) % 4
        (x0, y0), (x1, y1), (u0, v0), (u1, v1) = ring[i], ring[j], hole[i], hole[j]
        shell.face([(*edge.at(x, out), y) for x, y in ((x0, y0), (x1, y1), (u1, v1), (u0, v0))], frame)
        shell.face([(*edge.at(x0, 0), y0), (*edge.at(x1, 0), y1), (*edge.at(x1, out), y1), (*edge.at(x0, out), y0)], frame)
        if grilled:
            shell.face([(*edge.at(u0, out), v0), (*edge.at(u1, out), v1), (*edge.at(u1, back), v1), (*edge.at(u0, back), v0)], frame)
    shell.rect(edge, hole[0][0], hole[1][0], hole[0][1], hole[2][1], back, "glass_dark")
    if grilled:
        lo, hi, x0, x1 = hole[0][1], hole[2][1], hole[0][0], hole[1][0]
        for k in (1, 2, 3):
            y = lo + (hi - lo) * k / 4
            shell.rect(edge, x0, x1, y - .02, y + .02, out - .05, "metal_light")
        for k in range(1, 5):
            x = x0 + (x1 - x0) * k / 5
            shell.rect(edge, x - .018, x + .018, lo, hi, out - .04, "metal_light")
    elif kind == "stair":
        for k in range(1, 5):
            y = z0 + (z1 - z0) * k / 5
            shell.rect(edge, a, b, y - .07, y + .07, .09, "wall_white")
    elif kind not in ("vent", "slit"):
        shell.rect(edge, s - .03, s + .03, z0, z1, .06, frame)


def curtain(shell, layout, edge, a, b, rise, entrance):
    """Full-height glass bay with mullions. A tall one becomes a tower that stands on the roof behind the parapet."""
    glass = "glass_blue" if layout.code == "k18" else "glass_navy"
    top, foot, out = layout.roof + rise, 3.9 if edge is entrance else .5, .4
    back = -3.5 if rise > 2 else -.3
    side = [(a, back), (a, out)], [(b, out), (b, back)]
    for (s0, t0), (s1, t1) in side:
        lo = foot if t0 >= 0 or t1 >= 0 else layout.roof
        shell.face([(*edge.at(s0, t0), lo), (*edge.at(s1, t1), lo), (*edge.at(s1, t1), top), (*edge.at(s0, t0), top)], glass)
    shell.face([(*edge.at(b, back), layout.roof), (*edge.at(a, back), layout.roof), (*edge.at(a, back), top), (*edge.at(b, back), top)], "wall_white")
    shell.box(edge, a - .12, b + .12, back - .1, out + .12, top, top + .25, "pier_grey", bottom=True)
    shell.box(edge, a - .12, b + .12, 0, out + .12, foot - .3, foot, "pier_grey", bottom=True)
    n = round((b - a) / 1.55)
    for i in range(n + 1):
        s = a + (b - a) * i / n
        shell.box(edge, s - .04, s + .04, out, out + .07, foot, top, "metal_dark", top=False)
    rows = round((top - foot) / (layout.height / 2))
    for row in range(rows):
        z0, z1 = (foot + (top - foot) * k / rows for k in (row, row + 1))
        for i in range(n):  # a few panes catch the light differently
            pane = "glass_pane" if (i * 7 + row * 13 + i * row) % 17 == 0 else glass
            shell.rect(edge, a + (b - a) * i / n, a + (b - a) * (i + 1) / n, z0, z1, out, pane)
        if row:
            shell.rect(edge, a, b, z0 - .035, z0 + .035, out + .05, "metal_dark")


def porch(shell, edge, a, b, code):
    """Entrance on the assumed side: canopy, columns, steps, dark doors and, at 1.8K, the circular drive."""
    mid, half = (a + b) / 2, min((b - a) / 2 - .3, 5.0)
    shell.rect(edge, mid - half + .4, mid + half - .4, .35, 3.4, .06, "glass_dark")
    for i in range(7):
        s = mid - half + .4 + (2 * half - .8) * i / 6
        shell.box(edge, s - .05, s + .05, .05, .16, .35, 3.4, "metal_light")
    shell.box(edge, mid - half, mid + half, .45, 4.6, 3.35, 3.75, "trim_blue", top="roof", bottom=True)
    for s in (mid - half + .5, mid + half - .5):
        shell.box(edge, s - .25, s + .25, 3.7, 4.2, .35, 3.35, "wall_white")
    for k in range(2):
        shell.box(edge, mid - half, mid + half, 0, 4.6 + .35 * (1 - k), 0, .175 * (k + 1), "concrete")
    if code == "k18":
        c = edge.at(mid, 8.6)
        for r, z, mat in ((3.6, .03, "paving"), (2.2, .12, "grass")):
            shell.prism([(c[0] + r * math.cos(t * math.pi / 14), c[1] + r * math.sin(t * math.pi / 14)) for t in range(28)], 0, z, mat)


def piers(shell, layout, opened, glass, striped):
    """Grey vertical piers between windows, only where no storey has an opening in the way."""
    step = 2 if layout.code == "mega" else 1
    for edge in layout.edges:
        if edge.length < 6 or edge.ring and layout.code == "mega":
            continue
        used = [(s, SIZES[k][0] / 2 + .22) for floor in opened for s, k in floor[id(edge)]]
        rooms = sorted({round(s, 1) for s, h in used})
        spots = [.18, edge.length - .18]
        if id(edge) not in striped:
            spots += [(p + q) / 2 for p, q in zip(rooms, rooms[1:]) if q - p > 2.4][::step]
        for s in spots:
            hit = any(abs(s - o) < half for o, half in used) or any(g is edge and a - .4 < s < b + .4 for g, a, b, _ in glass)
            if not hit:
                shell.box(edge, s - .18, s + .18, 0, .2, 0, layout.roof + .25, "pier_grey")


def build_building(layout):
    glass, striped, entrance = features(layout)
    shell = Mesh("shell")
    opened = []
    for floor in range(layout.levels):
        found = openings(layout, layout.plan_of(floor), glass, striped)
        opened.append(found)
        for edge in layout.edges:
            for s, kind in found[id(edge)]:
                window(shell, edge, s, floor * layout.height, kind, layout.code)
    for edge, a, b, rise in glass:
        curtain(shell, layout, edge, a, b, rise, entrance)
        if edge is entrance:
            porch(shell, edge, a, b, layout.code)
    piers(shell, layout, opened, glass, striped)
    roofscape(shell, layout)
    ground(shell, layout)
    return [m.build() for m in [shell, *bands(layout, striped)]]
