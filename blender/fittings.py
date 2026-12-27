"""Furniture and sanitary ware. Each place gets a frame: x along the door wall, y from the door into the place."""
import math

from geom import centroid

TREADS = ("concrete", "wall_outside")


class Frame:
    def __init__(self, side):
        self.o, self.u, self.v = side.p, side.u, (-side.n[0], -side.n[1])

    def at(self, x, y):
        return (self.o[0] + self.u[0] * x + self.v[0] * y, self.o[1] + self.u[1] * x + self.v[1] * y)


def furnish(m, slot, side, door, z, layout):
    frame = Frame(side)
    far = [(p[0] - frame.o[0]) * frame.v[0] + (p[1] - frame.o[1]) * frame.v[1] for p in slot["poly"]]
    width, depth = side.length, max(far)

    def box(x0, x1, y0, y1, z0, z1, mat, top=None):
        m.box(frame, min(x0, x1), max(x0, x1), y0, y1, z + z0, z + z1, mat, top=top)

    kind = slot["kind"]
    if kind == "ROOM":
        room(box, width, depth, slot["beds"], door)
    elif kind == "WASHROOM":
        washroom(box, width, depth)
    elif kind == "COMMON":
        common(box, width, depth)
    elif kind == "OFFICE":
        table(box, width / 2 - .8, depth - 1.7, 1.6, .75)
        chair(box, width / 2, depth - .65, 1)
        chair(box, width / 2 - .4, depth - 2.3, -1)
        chair(box, width / 2 + .4, depth - 2.3, -1)
        box(.12, .57, .8, min(depth - .3, 2.6), 0, 1.12, "metal_light")
    elif kind == "WATER_POINT":
        box(width / 2 - .5, width / 2 + .5, depth - .62, depth - .08, 0, 1.15, "metal_light")
        box(width / 2 - .45, width / 2 + .45, depth - .85, depth - .62, .62, .7, "metal_dark")
        for x in (-.25, 0, .25):
            box(width / 2 + x - .03, width / 2 + x + .03, depth - .72, depth - .62, .85, .92, "trim_blue")
    elif kind == "LIFT":
        for a, b in ((-door / 2, -.01), (.01, door / 2)):
            box(width / 2 + a, width / 2 + b, -.03, .03, -z, 1.12, "metal_light")
        box(.25, width - .25, .3, depth - .2, 0, .06, "metal_dark")
        box(.25, width - .25, depth - .25, depth - .2, .06, .95, "metal_light")
    elif kind == "STAIRS" and len(slot["poly"]) == 4:
        flights(box, width, depth)
    elif kind == "STAIRS":
        spiral(m, slot, z)


def table(box, x, y, w, d, mat="wood"):
    box(x, x + w, y, y + d, .7, .75, mat)
    for a in (x + .04, x + w - .08):
        box(a, a + .04, y + .04, y + d - .04, 0, .7, "wood_dark", top=False)


def chair(box, x, y, back):
    """`back` is the side of the backrest: 1 deeper into the place, -1 towards the door."""
    box(x - .21, x + .21, y - .21, y + .21, .4, .45, "wood_dark")
    for a in (-.19, .15):
        box(x + a, x + a + .04, y - .19, y + .19, 0, .4, "metal_dark", top=False)
    edge = y + .17 if back > 0 else y - .21
    box(x - .21, x + .21, edge, edge + .04, .45, .88, "wood_dark")


def room(box, w, d, beds, door):
    """Bed head under the window, then desk, then cupboard beside the door; mirrored for the second resident."""
    gap = .12
    bed, desk = .9, 1.0 if d > 3.5 else .62
    cup = min(.55, d - gap * 2 - 1.95 - desk - .08)
    for k in range(beds):
        if k > 1:
            break  # bunk beds are not modelled
        at = (lambda x: x) if k == 0 else (lambda x: w - x)
        y1 = d - gap
        y0 = y1 - 1.95
        box(at(gap), at(gap + bed), y0, y1, 0, .34, "wood_dark", top=False)
        box(at(gap + .02), at(gap + bed - .02), y0 + .03, y1 - .03, .34, .48, "mattress")
        box(at(gap + .01), at(gap + bed - .01), y0 + .02, y0 + 1.25, .35, .51, "blanket_warm" if k else "blanket")
        box(at(gap + .15), at(gap + bed - .15), y1 - .42, y1 - .1, .48, .58, "ceramic")
        dx0, dx1 = sorted((at(gap), at(gap + .58)))
        ty = y0 - .05 - desk
        box(dx0, dx1, ty, ty + desk, .7, .75, "wood")
        box(dx0, dx1, ty, ty + .04, 0, .7, "wood", top=False)
        box(dx0, dx1, ty + desk - .04, ty + desk, 0, .7, "wood", top=False)
        cx = at(gap + .58 + .16)
        box(cx - .2, cx + .2, ty + .3, ty + .7, .4, .45, "wood_dark")
        box(cx - .17, cx + .17, ty + .33, ty + .67, 0, .4, "metal_dark", top=False)
        bx = at(gap + .58 + .34)
        box(bx - .02, bx + .02, ty + .3, ty + .7, .45, .85, "wood_dark")
        width = min(w / 2 - door / 2 - gap - .08, 1.0)
        box(at(gap), at(gap + width), gap, gap + cup, 0, 1.12, "wood")
    x = w / 2 - door / 2
    box(x, x + .04, .06, .06 + door - .05, 0, 1.1, "wood_dark")  # door leaf, standing open


def washroom(box, w, d):
    """Cubicles down one long side, showers and basins down the other."""
    if w > d:  # work along the longer side, whichever wall the door is on
        across = box
        box = lambda x0, x1, y0, y1, z0, z1, mat, top=None: across(y0, y1, min(x0, x1), max(x0, x1), z0, z1, mat, top)
        w, d, door_at = d, w, "long"
    else:
        door_at = "end"
    g, deep = .1, 1.35
    # The door wall is x = 0 when the door is on a long side: keep the cubicles on the far wall then.
    at = (lambda x: w - x) if door_at == "long" else (lambda x: x)
    n = int((d - 2 * g) / 1.0)
    step = (d - 2 * g) / n
    for i in range(n):
        y = g + i * step
        if i:
            box(at(g), at(deep), y - .02, y + .02, .1, 1.12, "partition")
        box(at(deep), at(deep + .04), y + .04, y + step * .28, .1, 1.12, "partition")
        box(at(deep), at(deep + .04), y + step * .32, y + step - .04, .1, 1.05, "ceramic")
        c = y + step / 2
        box(at(g + .02), at(g + .2), c - .19, c + .19, .38, .8, "ceramic")
        box(at(g + .2), at(g + .66), c - .18, c + .18, 0, .42, "ceramic")
        box(at(g + .26), at(g + .6), c - .11, c + .11, .42, .43, "glass_dark")
    # Other side: basins near the door end, showers at the far end. Leave the doorway clear.
    lo, hi = (g, d / 2 - .8) if door_at == "long" else (1.0, d - g - (2.2 if w > 4 else 0))
    if w - deep > 1.4:
        box(at(w - g), at(w - g - .5), lo, hi, .74, .82, "wood_dark")
        count = max(int((hi - lo) / .8), 1)
        for i in range(count):
            c = lo + (hi - lo) * (i + .5) / count
            box(at(w - g - .08), at(w - g - .44), c - .22, c + .22, .82, .9, "ceramic", top="window_glass")
            box(at(w - g - .02), at(w - g - .1), c - .02, c + .02, .9, 1.05, "metal_light")
        first = d / 2 + .8 if door_at == "long" else hi + .1
        showers = int((d - g - first) / .95)
        for i in range(showers):
            y = first + (d - g - first) * i / showers
            box(at(w - g), at(w - g - 1.0), y - .02, y + .02, 0, 1.12, "partition")
            box(at(w - g - .05), at(w - g - .95), y + .06, y + .88, 0, .05, "ceramic", top="place_water_point")
            box(at(w - g - .02), at(w - g - .1), y + .44, y + .5, .5, 1.12, "metal_light")


def common(box, w, d):
    """Television on a side wall with benches in front, then study tables with chairs."""
    if d > w:  # the door is on a short wall: turn the layout so the television is at the far end
        across, deep = box, d
        box = lambda x0, x1, y0, y1, z0, z1, mat, top=None: across(y0, y1, deep - x1, deep - x0, z0, z1, mat, top)
        w, d = d, w
    box(.1, .16, d / 2 - .8, d / 2 + .8, .45, 1.12, "screen")
    box(.1, .5, d / 2 - .9, d / 2 + .9, 0, .4, "wood")
    for x in (2.0, 3.0):
        box(x, x + .45, d / 2 - 1.1, d / 2 + 1.1, .36, .44, "blanket")
        for y in (-.95, .9):
            box(x + .05, x + .4, d / 2 + y, d / 2 + y + .05, 0, .36, "metal_dark", top=False)
    x = 4.4
    while x + 1.8 < w - .2:
        for y in ([d / 2 + .1] if d < 4.5 else [d / 2 - 1.3, d / 2 + 1.0]):
            if y > 1.0 or not w / 2 - 2 < x < w / 2 + 1.2:
                table(box, x, y, 1.6, .8)
                for c in (x + .4, x + 1.2):
                    chair(box, c, y - .3, -1)
                    chair(box, c, y + 1.1, 1)
        x += 2.6


def flights(box, w, d):
    """Two flights side by side. Heights are squeezed so the stair reads over the cut walls."""
    half, n, start = w / 2 - .12, 9, .5
    run = (d - start - 1.15) / n
    for i in range(n):
        y = start + i * run
        y2 = d - 1.15 - i * run
        box(.1, half, y, y + run, 0, .1 * (i + 1), "concrete", TREADS[i % 2])
        box(w - half, w - .1, y2 - run, y2, 0, 1.0 + .1 * (i + 1), "concrete", TREADS[i % 2])
    box(.1, w - .1, d - 1.15, d - .1, 0, 1.0, "concrete")
    box(w / 2 - .04, w / 2 + .04, start, d - 1.2, 0, 1.3, "metal_light")


def spiral(m, slot, z):
    """The central stair winds round a six-sided well."""
    ring = [tuple(p) for p in slot["poly"]]
    c, steps = centroid(ring), 5
    mix = lambda a, b, t: (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
    k = 0
    for a, b in zip(ring[1:], ring[2:] + ring[:1]):  # one side stays open as the way in
        for i in range(steps):
            p, q = mix(a, b, i / steps), mix(a, b, (i + 1) / steps)
            k += 1
            m.prism([mix(c, p, .97), mix(c, q, .97), mix(c, q, .45), mix(c, p, .45)], z, z + .07 * k, "concrete", top=TREADS[k % 2])
    m.prism([mix(c, p, .42) for p in ring], z, z + .06, "metal_dark")
