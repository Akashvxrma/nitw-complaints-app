"""Builds the hostel models from packages/shared/data/hostels/*.json.

Run: blender -b --python blender/build_hostels.py          (writes apps/web/public/models/hostels/)
Then: blender -b --python blender/check.py
Node names and axes: "3D contract" in docs/api-contract.md. What is official and what is assumed: blender/README.md.
"""
import json
import sys
from pathlib import Path

import bpy

HERE = Path(__file__).parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE))

from facade import build_building  # noqa: E402
from geom import Layout  # noqa: E402
from mesh import clear, export  # noqa: E402
from storey import build_storey  # noqa: E402

OUT = HERE.parent / "apps/web/public/models/hostels"
BLEND, BLEND_LIMIT = HERE / "hostels.blend", 10_000_000


def triangles(objects):
    return sum(len(p.vertices) - 2 for o in objects for p in o.data.polygons)


def write(name, objects):
    export(OUT / name)
    size = (OUT / name).stat().st_size
    print(f"{name}: {size / 1000:.0f} kB, {triangles(objects)} triangles, {len(objects)} nodes")
    return size


def save_blend(layouts):
    """Both buildings side by side for a person to open. Object names get a prefix, because the two share band names."""
    clear()
    for i, layout in enumerate(layouts):
        group = bpy.data.collections.new(layout.code)
        bpy.context.scene.collection.children.link(group)
        for obj in build_building(layout):
            bpy.context.scene.collection.objects.unlink(obj)
            group.objects.link(obj)
            obj.name = f"{layout.code} {obj.name}"
            obj.location.x = i * 150
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND), compress=True, check_existing=False)
    size = BLEND.stat().st_size
    if size > BLEND_LIMIT:
        BLEND.unlink()
    print(f"hostels.blend: {size / 1000:.0f} kB" + (" - over the limit, not kept" if size > BLEND_LIMIT else ""))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    manifest, layouts = {}, [Layout("k18"), Layout("mega")]
    for layout in layouts:
        code = layout.code
        clear()
        sizes = {f"{code}.glb": write(f"{code}.glb", build_building(layout))}
        plans = []
        for i, plan in enumerate(layout.plans):
            clear()
            name = f"{code}-plan-{i}.glb"
            sizes[name] = write(name, build_storey(layout, i))
            plans.append({"file": name, "floors": plan["floors"]})
        manifest[code] = {"building": f"{code}.glb", "floorHeightM": layout.height, "levels": layout.levels, "plans": plans, "bytes": sizes}
    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    save_blend(layouts)


try:
    main()
except Exception:  # Blender would otherwise exit with 0
    import traceback
    traceback.print_exc()
    sys.exit(1)
