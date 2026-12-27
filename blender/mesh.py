"""Mesh builder, materials and GLB export. One Mesh becomes one object; faces wind outwards, so back-face culling is safe."""
import bpy
from mathutils.geometry import tessellate_polygon

from geom import area, cross

# name: (sRGB hex, roughness, metallic)
MATERIALS = {
    "wall_white": ("ECEBE4", .9, 0), "wall_coral": ("E3A184", .9, 0), "pier_grey": ("9AA3AC", .85, 0),
    "trim_blue": ("4F93BE", .8, 0), "glass_blue": ("2559A0", .12, .35), "glass_navy": ("1B3E72", .12, .35),
    "glass_pane": ("34689F", .1, .35),
    "glass_dark": ("2B3440", .25, .2), "metal_dark": ("3C434B", .5, .5), "metal_light": ("B9C2CB", .35, .7),
    "roof": ("BDB8AE", .95, 0), "concrete": ("A9A8A3", .95, 0), "paving": ("8F8C88", 1, 0), "grass": ("7C9A5B", 1, 0),
    "tank_black": ("24272B", .6, 0),
    "slab": ("D3CEC4", .95, 0), "wall_outside": ("E6E2D9", .9, 0), "wall_inside": ("F2EFE8", .9, 0),
    "wall_cut": ("59616B", .9, 0), "window_glass": ("7FB2DA", .15, .1),
    "wood": ("B98A5A", .7, 0), "wood_dark": ("8A6240", .7, 0), "mattress": ("F4F1EA", .95, 0), "blanket": ("5D7FA8", .95, 0),
    "blanket_warm": ("B9745A", .95, 0),
    "ceramic": ("FBFCFC", .3, 0), "partition": ("8FB9C4", .6, 0), "screen": ("16191D", .25, .1),
    "place_room": ("E9D9BC", .9, 0), "place_washroom": ("9CC9D6", .7, 0), "place_water_point": ("5FA8E0", .7, 0),
    "place_lift": ("B7B4C6", .7, 0), "place_stairs": ("D8B48F", .9, 0), "place_common": ("B6CFA4", .9, 0),
    "place_office": ("D7B9CF", .9, 0), "place_mess": ("E5C58A", .9, 0), "place_corridor": ("D3CEC4", .9, 0),
}


def linear(hexa):
    rgb = [int(hexa[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in rgb) + (1.0,)


def material(name):
    """A palette material, or a `band_*` one whose colour comes from the mesh, so the web can tint it with `material.color`."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.use_backface_culling = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    hexa, rough, metal = MATERIALS.get(name, ("FFFFFF", .9, 0))
    bsdf.inputs["Base Color"].default_value = mat.diffuse_color = linear(hexa)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if name.startswith("band_"):
        node = mat.node_tree.nodes.new("ShaderNodeVertexColor")
        node.layer_name = "Color"
        mat.node_tree.links.new(node.outputs["Color"], bsdf.inputs["Base Color"])
    return mat


class Mesh:
    def __init__(self, name):
        self.name, self.verts, self.faces, self.mats, self.slot, self.cols = name, [], [], [], [], []

    def face(self, pts, mat, col=None):
        n = len(self.verts)
        self.verts += pts
        self.faces.append(range(n, n + len(pts)))
        if mat not in self.mats:
            self.mats.append(mat)
        self.slot.append(self.mats.index(mat))
        self.cols.append(col)

    def rect(self, edge, s0, s1, z0, z1, t, mat, col=None):
        """Upright rectangle on a wall, t metres in front of it, facing out."""
        a, b = edge.at(s0, t), edge.at(s1, t)
        self.face([(*a, z0), (*b, z0), (*b, z1), (*a, z1)], mat, col)

    def prism(self, ring, z0, z1, mat, col=None, top=None, bottom=False):
        """Upright volume on a ring of either winding. `top` is another material for the lid, or False for none."""
        ring = ring if area(ring) > 0 else ring[::-1]
        for a, b in zip(ring, ring[1:] + ring[:1]):
            self.face([(*a, z0), (*b, z0), (*b, z1), (*a, z1)], mat, col)
        if top is not False:
            self.flat([ring], z1, top or mat, col)
        if bottom:
            self.flat([ring], z0, mat, col, up=False)

    def box(self, frame, x0, x1, y0, y1, z0, z1, mat, col=None, top=None, bottom=False):
        """Box in a frame: anything with `at(x, y)`, such as an Edge."""
        self.prism([frame.at(x0, y0), frame.at(x1, y0), frame.at(x1, y1), frame.at(x0, y1)], z0, z1, mat, col, top, bottom)

    def flat(self, rings, z, mat, col=None, up=True):
        """Level surface; every ring after the first is a hole."""
        if len(rings) == 1 and len(rings[0]) == 4:
            ring = rings[0] if (area(rings[0]) > 0) == up else rings[0][::-1]
            self.face([(*p, z) for p in ring], mat, col)
            return
        pts = [p for r in rings for p in r]
        for tri in tessellate_polygon([[(*p, 0) for p in r] for r in rings]):
            a, b, c = (pts[i] for i in tri)
            turn = cross((b[0] - a[0], b[1] - a[1]), (c[0] - a[0], c[1] - a[1]))
            if abs(turn) > 1e-6:
                self.face([(*p, z) for p in ((a, b, c) if (turn > 0) == up else (a, c, b))], mat, col)

    def build(self):
        mesh = bpy.data.meshes.new(self.name)
        mesh.from_pydata(self.verts, [], [list(f) for f in self.faces])
        for m in self.mats:
            mesh.materials.append(material(m))
        mesh.polygons.foreach_set("material_index", self.slot)
        if any(self.cols):
            attr = mesh.color_attributes.new("Color", "FLOAT_COLOR", "CORNER")
            attr.data.foreach_set("color", [v for f, c in zip(self.faces, self.cols) for _ in f for v in linear(c)])
        mesh.update()
        obj = bpy.data.objects.new(self.name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        if obj.name != self.name:
            raise ValueError(f"duplicate object name {self.name}")
        return obj


def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def export(path):
    bpy.ops.export_scene.gltf(
        filepath=str(path), export_format="GLB", export_yup=True, export_animations=False, export_texcoords=False,
        export_vertex_color="MATERIAL", export_draco_mesh_compression_enable=True, export_draco_mesh_compression_level=7,
        export_draco_position_quantization=16, export_draco_normal_quantization=8)
