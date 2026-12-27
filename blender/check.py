"""Loads the exported GLBs and fails when they break the 3D contract.

Run: blender -b --python blender/check.py
Checks node names, that every place sits on its polygon (so a mirrored axis fails), that the bands cover each storey's walls,
the bounding box against the outline, the manifest and the budgets.
"""
import json
import sys
from pathlib import Path

import bpy

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))

from geom import Layout  # noqa: E402

MODELS = Path(__file__).parent.parent / "apps/web/public/models/hostels"
BUDGET = {"building": (1_500_000, 150_000), "plan": (1_000_000, 120_000)}
SLACK = 1.5
problems = []


def expect(ok, message):
    if not ok:
        problems.append(message)


def load(name):
    """{node: (min corner, max corner, wall area)} in layout axes, after a real Draco decode."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(MODELS / name))
    nodes, triangles, draws = {}, 0, 0
    for obj in bpy.context.scene.objects:
        if obj.type != "MESH":
            problems.append(f"{name}: {obj.name} is not a mesh")
            continue
        pts = [obj.matrix_world @ v.co for v in obj.data.vertices]
        walls = sum(p.area for p in obj.data.polygons if abs(p.normal.z) < .1)
        nodes[obj.name] = (tuple(min(p[i] for p in pts) for i in range(3)), tuple(max(p[i] for p in pts) for i in range(3)), walls)
        triangles += sum(len(p.vertices) - 2 for p in obj.data.polygons)
        draws += len(obj.data.materials)
    return nodes, triangles, draws


def common_checks(name, kind, layout, want):
    nodes, triangles, draws = load(name)
    size = (MODELS / name).stat().st_size
    expect(not want - set(nodes), f"{name}: missing {sorted(want - set(nodes))[:8]}")
    expect(not set(nodes) - want, f"{name}: extra or misnamed {sorted(set(nodes) - want)[:8]}")
    limit, most = BUDGET[kind]
    expect(size < limit, f"{name}: {size} bytes, budget {limit}")
    expect(triangles < most, f"{name}: {triangles} triangles, budget {most}")
    for axis in (0, 1):
        for pick, i in ((min, 0), (max, 1)):
            model, outline = pick(n[i][axis] for n in nodes.values()), pick(p[axis] for p in layout.outline)
            expect(abs(model - outline) <= SLACK, f"{name}: {'xy'[axis]} {pick.__name__} is {model:.2f}, outline {outline:.2f}")
    print(f"{name}: {size / 1000:.0f} kB, {triangles} triangles, {len(nodes)} nodes, {draws} draw calls")
    return nodes


def check_building(layout):
    blocks = [p["code"] for p in layout.parts]
    want = {"shell"} | {f"band_{b}_{f:02d}" for b in blocks for f in range(layout.levels)}
    nodes = common_checks(f"{layout.code}.glb", "building", layout, want)
    length = sum(e.length for e in layout.edges)
    for f in range(layout.levels):
        row = [nodes[n] for b in blocks if (n := f"band_{b}_{f:02d}") in nodes]
        expect(sum(r[2] for r in row) >= length * layout.height * .995, f"{layout.code}: floor {f} bands leave part of the walls open")
        low, high = f * layout.height, (f + 1) * layout.height
        expect(all(abs(r[0][2] - low) < .15 and abs(r[1][2] - high) < .15 for r in row), f"{layout.code}: floor {f} bands at the wrong height")


def check_plan(layout, i):
    slots, name = layout.plans[i]["slots"], f"{layout.code}-plan-{i}.glb"
    nodes = common_checks(name, "plan", layout, {"slab", "walls", "fittings"} | {f"{s['block']}_{s['slot']}" for s in slots})
    for s in slots:
        node = nodes.get(f"{s['block']}_{s['slot']}")
        if node:
            off = max(abs(pick(p[a] for p in s["poly"]) - node[k][a]) for a in (0, 1) for k, pick in ((0, min), (1, max)))
            expect(off < .05, f"{name}: {s['block']}_{s['slot']} is {off:.2f} m away from its polygon")
    expect(abs(nodes["slab"][1][2]) < .01, f"{name}: the floor is not at height 0")


def main():
    manifest = json.loads((MODELS / "manifest.json").read_text())
    for code in ("k18", "mega"):
        layout, entry = Layout(code), manifest[code]
        check_building(layout)
        for i in range(len(layout.plans)):
            check_plan(layout, i)
        plans = [{"file": f"{code}-plan-{i}.glb", "floors": p["floors"]} for i, p in enumerate(layout.plans)]
        same = (entry["building"], entry["plans"], entry["levels"], entry["floorHeightM"]) == (f"{code}.glb", plans, layout.levels, layout.height)
        expect(same, f"manifest: {code} does not match the layout")
        expect(all((MODELS / f).stat().st_size == n for f, n in entry["bytes"].items()), f"manifest: {code} byte sizes are stale")


try:
    main()
except Exception as error:  # Blender would otherwise exit with 0
    problems.append(f"stopped: {error!r}")
print("\n".join(f"FAIL {p}" for p in problems) or "OK: models match the contract")
sys.exit(bool(problems))
