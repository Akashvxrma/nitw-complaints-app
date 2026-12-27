"""Renders previews of the exported GLBs, so what is checked is what ships.

Run: blender -b --python blender/preview.py -- <out dir> [name:view ...]   (no names: the four kept in blender/previews)
"""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

MODELS = Path(__file__).parent.parent / "apps/web/public/models/hostels"
# view: (target x, y, z), distance, heading in degrees (0 = seen from the south, 90 = from the east), height angle, lens
VIEWS = {
    "k18:south": ((0, -4, 7), 200, 14, 22, 40), "k18:top": ((0, 0, 8), 200, 20, 52, 40), "k18:west": ((-40, 0, 14), 130, -70, 18, 40),
    "k18:door": ((3, -34, 9), 48, 18, 14, 35), "k18:windows": ((30, -18, 12), 34, 10, 5, 45),
    "mega:west": ((0, 0, 4), 182, -62, 26, 40), "mega:top": ((0, 0, 5), 190, -40, 55, 40), "mega:door": ((0, -1, 9), 60, -84, 22, 24),
    "mega:east": ((0, 0, 7), 170, 118, 24, 40), "mega:roof": ((-20, 20, 24), 60, -30, 35, 40),
    "k18-plan-2:all": ((0, 0, 0), 175, 0, 58, 40), "k18-plan-2:wing": ((-60, -28, 0), 34, 20, 48, 35), "k18-plan-2:core": ((0, -2, 0), 42, 0, 50, 35),
    "k18-plan-2:hall": ((3, -28, 0), 30, 0, 48, 35), "k18-plan-0:all": ((0, 0, 0), 175, 0, 58, 40),
    "mega-plan-0:all": ((0, -7, 0), 192, 0, 62, 40), "mega-plan-0:block": ((-30, 20, 0), 50, 0, 50, 35), "mega-plan-0:close": ((-42, 36, 0), 20, 10, 48, 35),
    "mega-plan-0:r37": ((-14.5, -40, 0), 14, 0, 60, 35), "mega-plan-0:wash": ((-40, 28, 0), 15, 40, 50, 35), "mega-plan-0:stairs": ((-22, 28, 0), 14, 30, 50, 35), "mega-plan-0:hall": ((-35, 14, 0), 15, 30, 50, 35),
    "k18-plan-2:wash": ((-58, -40, 0), 18, 40, 50, 35), "k18-plan-2:rooms": ((-26, 15, 0), 18, 0, 50, 35), "mega-plan-0:cooler": ((-37, 25, 0), 9, 200, 45, 35),
}
KEEP = ["k18:south", "mega:west", "k18-plan-2:all", "mega-plan-0:all"]


def scene():
    s = bpy.context.scene
    s.render.engine = "BLENDER_EEVEE"
    s.eevee.taa_render_samples = 24
    s.render.resolution_x, s.render.resolution_y = 1200, 800
    s.render.image_settings.file_format = "WEBP"
    s.render.image_settings.quality = 88
    s.view_settings.view_transform = "AgX"
    s.view_settings.look = "AgX - Medium High Contrast"
    s.world = bpy.data.worlds.new("sky")
    s.world.use_nodes = True
    s.world.node_tree.nodes["Background"].inputs[0].default_value = (.62, .74, .9, 1)
    s.world.node_tree.nodes["Background"].inputs[1].default_value = .8
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy, sun.data.angle = 4.6, .02
    sun.rotation_euler = (math.radians(48), 0, math.radians(-38))
    camera = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
    camera.data.clip_end = 1000
    for o in (sun, camera):
        s.collection.objects.link(o)
    s.camera = camera
    return s, camera


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    out, names = Path(args[0]), args[1:] or KEEP
    for name in names:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        s, camera = scene()
        bpy.ops.import_scene.gltf(filepath=str(MODELS / f"{name.split(':')[0]}.glb"))
        ground = bpy.data.meshes.new("ground")
        low = -.32 if "plan" in name else -.02
        ground.from_pydata([(x, y, low) for x, y in ((-400, -400), (400, -400), (400, 400), (-400, 400))], [], [(0, 1, 2, 3)])
        paint = bpy.data.materials.new("ground")
        paint.use_nodes = True
        paint.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.2, .25, .15, 1) if low > -.1 else (.55, .56, .58, 1)
        ground.materials.append(paint)
        s.collection.objects.link(bpy.data.objects.new("ground", ground))
        target, distance, heading, up, lens = VIEWS[name]
        a, b = math.radians(heading), math.radians(up)
        direction = Vector((math.sin(a) * math.cos(b), -math.cos(a) * math.cos(b), math.sin(b)))
        camera.location = Vector(target) + direction * distance
        camera.rotation_euler = (math.pi / 2 - b, 0, a)
        camera.data.lens = lens
        s.render.filepath = str(out / f"{name.replace(':', '-')}.webp")
        bpy.ops.render.render(write_still=True)


main()
