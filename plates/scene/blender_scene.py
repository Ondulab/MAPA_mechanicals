"""
Renders of the assembled MAPA bird (Blender, Cycles).

Run by ../render_scene.sh: blender -b --python scene/blender_scene.py -- <plate.glb> <folder> [preview]

Stack, from bottom to top (dimensions: plate.py and board/generate.py):
  M3 button-head screws, plate (side F up), flat LiPo battery on foam,
  female-female standoffs, ESP32-Audio-Kit, male-female standoffs, plate (side F up), screws.
The plate comes from KiCad (GLB export with solder mask and silkscreen); the board is
a mock-up built from generate.py (volumes and heights, no passive components).
"""
import math
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import plate as G  # noqa: E402

C = G.C
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
GLB = argv[0]
OUTPUT = argv[1]
PREVIEW = len(argv) > 2 and argv[2] == "preview"

MM = 0.001
W, D = G.W, G.D
T_BOARD = C.BOARD["pcb"]["t"]
H_BELOW, H_ABOVE = G.STANDOFF_BELOW, G.STANDOFF_ABOVE
HEAD_D, HEAD_H = 5.7, 1.65          # ISO 7380 M3
HEX = 5.5                           # M3 standoff: 5.5 across flats

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


# ------------------------------------------------------------------ materials
def material(name, colour, metal=0.0, rough=0.5, emission=None, strength=0.0, coat=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*colour, 1)
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    if coat:
        b.inputs["Coat Weight"].default_value = coat
        b.inputs["Coat Roughness"].default_value = 0.25
    if emission:
        b.inputs["Emission Color"].default_value = (*emission, 1)
        b.inputs["Emission Strength"].default_value = strength
    return m


M = {
    "brass": material("brass", (0.80, 0.58, 0.28), 1.0, 0.28),
    "steel": material("stainless steel", (0.78, 0.78, 0.80), 1.0, 0.22),
    "steel_matte": material("matte steel", (0.70, 0.70, 0.72), 1.0, 0.45),
    "recess": material("recess", (0.01, 0.01, 0.01), 0.0, 0.8),
    "pcb": material("board solder mask", (0.015, 0.015, 0.018), 0.0, 0.35, coat=0.4),
    "edge": material("FR4 edge", (0.25, 0.24, 0.16), 0.0, 0.6),
    "black": material("black plastic", (0.02, 0.02, 0.022), 0.0, 0.45),
    "white": material("white plastic", (0.85, 0.83, 0.78), 0.0, 0.5),
    "red": material("DIP", (0.55, 0.05, 0.04), 0.0, 0.4),
    "gold": material("gold", (1.0, 0.76, 0.33), 1.0, 0.2),
    "module": material("module", (0.03, 0.06, 0.12), 0.0, 0.4, coat=0.3),
    "felt": material("mic felt", (0.03, 0.03, 0.03), 0.0, 0.95),
    "led_green": material("green LED", (0.2, 1.0, 0.3), 0.0, 0.2, (0.2, 1.0, 0.3), 12.0),
    "led_red": material("red LED", (1.0, 0.1, 0.05), 0.0, 0.2, (1.0, 0.1, 0.05), 6.0),
    "cable": material("cable", (0.015, 0.015, 0.016), 0.0, 0.55),
    "pouch": material("LiPo aluminium pouch", (0.80, 0.80, 0.82), 1.0, 0.32),
    "label": material("battery label", (0.05, 0.16, 0.42), 0.0, 0.45),
    "kapton": material("Kapton", (0.80, 0.42, 0.06), 0.0, 0.25, coat=0.6),
    "foam": material("adhesive foam", (0.06, 0.06, 0.065), 0.0, 0.95),
    "wire_red": material("red wire", (0.55, 0.03, 0.02), 0.0, 0.4),
    "wire_black": material("black wire", (0.02, 0.02, 0.02), 0.0, 0.4),
}


def wood():
    m = bpy.data.materials.new("oak")
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.42
    coord = nt.nodes.new("ShaderNodeTexCoord")
    mapn = nt.nodes.new("ShaderNodeMapping")
    mapn.inputs["Scale"].default_value = (1.0, 0.05, 1.0)
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.inputs["Scale"].default_value = 18.0
    wave.inputs["Distortion"].default_value = 14.0
    wave.inputs["Detail"].default_value = 8.0
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 25.0
    noise.inputs["Detail"].default_value = 12.0
    noise.inputs["Roughness"].default_value = 0.65
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "FLOAT"
    mix.inputs["Factor"].default_value = 0.6
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (0.16, 0.09, 0.045, 1)
    ramp.color_ramp.elements[1].color = (0.42, 0.26, 0.14, 1)
    nt.links.new(coord.outputs["Object"], mapn.inputs["Vector"])
    nt.links.new(mapn.outputs["Vector"], wave.inputs["Vector"])
    nt.links.new(mapn.outputs["Vector"], noise.inputs["Vector"])
    nt.links.new(wave.outputs["Fac"], mix.inputs["A"])
    nt.links.new(noise.outputs["Fac"], mix.inputs["B"])
    nt.links.new(mix.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    return m


# ------------------------------------------------------------------ volumes (mm)
ASSEMBLY = []      # objects of the assembly (no cables, no table)


def _finish(o, mat, bevel, group=True):
    o.data.materials.append(mat)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel:
        mod = o.modifiers.new("bevel", "BEVEL")
        mod.width = bevel * MM
        mod.segments = 2
        mod.limit_method = "ANGLE"
    bpy.ops.object.shade_smooth_by_angle() if hasattr(bpy.ops.object, "shade_smooth_by_angle") else None
    if group:
        ASSEMBLY.append(o)
    return o


def box(x0, x1, y0, y1, z0, z1, mat, bevel=0.15, group=True):
    bpy.ops.mesh.primitive_cube_add(size=1, location=((x0 + x1) / 2 * MM, (y0 + y1) / 2 * MM, (z0 + z1) / 2 * MM))
    o = bpy.context.object
    o.scale = ((x1 - x0) * MM, (y1 - y0) * MM, (z1 - z0) * MM)
    return _finish(o, mat, bevel, group)


def cylinder(x, y, z0, z1, r, mat, sides=48, bevel=0.1, group=True):
    """Vertical cylinder from z0 to z1."""
    bpy.ops.mesh.primitive_cylinder_add(vertices=sides, radius=r * MM, depth=(z1 - z0) * MM,
                                        location=(x * MM, y * MM, (z0 + z1) / 2 * MM))
    return _finish(bpy.context.object, mat, bevel, group)


def cyl_x(x0, x1, y, z, r, mat, sides=48, bevel=0.1, group=True):
    """Cylinder along x, from x0 to x1."""
    bpy.ops.mesh.primitive_cylinder_add(vertices=sides, radius=r * MM, depth=(x1 - x0) * MM,
                                        location=((x0 + x1) / 2 * MM, y * MM, z * MM),
                                        rotation=(0, math.pi / 2, 0))
    return _finish(bpy.context.object, mat, bevel, group)


def dome(x, y, z, direction, mat):
    """Button screw head resting at z, pointing up (direction +1) or down (-1)."""
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=1,
                                         location=(x * MM, y * MM, z * MM))
    o = bpy.context.object
    o.scale = (HEAD_D / 2 * MM, HEAD_D / 2 * MM, HEAD_H * MM)
    _finish(o, mat, 0)
    bpy.ops.object.shade_smooth()
    # hex socket
    bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=1.15 * MM, depth=0.4 * MM,
                                        location=(x * MM, y * MM, (z + direction * (HEAD_H - 0.12)) * MM))
    _finish(bpy.context.object, M["recess"], 0)


# ------------------------------------------------------------------ plates (KiCad)
def import_plate():
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=GLB)
    objs = [o for o in bpy.data.objects if o not in before and o.type == "MESH"]
    for o in bpy.data.objects:
        if o not in before and o.type == "EMPTY":
            bpy.data.objects.remove(o)
    # materials: satin solder mask, matte silkscreen, FR4 edge
    for o in objs:
        for i, m in enumerate(o.data.materials):
            b = m.node_tree.nodes.get("Principled BSDF")
            c = b.inputs["Base Color"].default_value
            if c[0] > 0.8:
                b.inputs["Roughness"].default_value = 0.7
            elif c[0] < 0.1:
                o.data.materials[i] = material("plate black solder mask", (0.006, 0.006, 0.007), 0.0, 0.22)
            else:
                o.data.materials[i] = M["edge"]
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    o = bpy.context.object
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    xs = [v.co.x for v in o.data.vertices]
    ys = [v.co.y for v in o.data.vertices]
    zs = [v.co.z for v in o.data.vertices]
    dx, dy, dz = -min(xs), -min(ys), -min(zs)
    for v in o.data.vertices:
        v.co += Vector((dx, dy, dz))
    o.name = "plate"
    # horizontal FR4 faces coincide with the solder mask: keep only the edge
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(o.data)
    i_edge = list(o.data.materials).index(M["edge"])
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index == i_edge and abs(f.normal.z) > 0.9],
                     context="FACES")
    bm.to_mesh(o.data)
    bm.free()
    thickness = (max(zs) - min(zs)) / MM
    return o, thickness


plate_bottom, T_PLATE = import_plate()
plate_top = plate_bottom.copy()
plate_top.data = plate_bottom.data
bpy.context.collection.objects.link(plate_top)

Z_BOARD = T_PLATE + H_BELOW             # underside of the board
Z0 = Z_BOARD + T_BOARD                  # top of the board (generate.py frame: z = 0)
Z_PLATE_TOP = Z0 + H_ABOVE
plate_top.location.z = Z_PLATE_TOP * MM
ASSEMBLY += [plate_bottom, plate_top]

# ------------------------------------------------------------------ hardware
R_HEX = HEX / 2 / math.cos(math.pi / 6)
for x, y in G.HOLES:
    o = cylinder(x, y, T_PLATE, Z_BOARD, R_HEX, M["brass"], sides=6, bevel=0.25)
    o.rotation_euler.z = math.pi / 6
    o = cylinder(x, y, Z0, Z_PLATE_TOP, R_HEX, M["brass"], sides=6, bevel=0.25)
    o.rotation_euler.z = math.pi / 6
    dome(x, y, 0, -1, M["steel"])
    dome(x, y, Z_PLATE_TOP + T_PLATE, +1, M["steel"])


# ------------------------------------------------------------------ board (mock-up)
def board():
    z = Z0
    box(0, W, 0, D, Z_BOARD, Z0, M["pcb"], bevel=0.3)
    # mounting holes: gold pads
    for x, y in G.HOLES:
        cylinder(x, y, Z0, Z0 + 0.04, C.BOARD["holes"]["pad"] / 2, M["gold"], bevel=0)
    # ESP32-A1S module: PCB, shield, printed antenna
    m = C.BOARD["module"]
    box(m["x0"], m["x1"], m["y0"], m["y1"], z, z + 0.8, M["module"], bevel=0.1)
    box(m["x0"] + 0.8, m["x1"] - 0.8, m["y0"] + 0.8, m["y1"] - 9.0, z + 0.8, z + m["h"], M["steel_matte"], bevel=0.3)
    for i in range(5):
        xa = m["x0"] + 2.5 + i * 2.8
        box(xa, xa + 0.5, m["y1"] - 7.5, m["y1"] - 1.5, z + 0.8, z + 0.84, M["gold"], bevel=0)
        if i < 4:
            yy = m["y1"] - 1.5 if i % 2 == 0 else m["y1"] - 7.5
            box(xa, xa + 3.3, yy - 0.5, yy, z + 0.8, z + 0.84, M["gold"], bevel=0)
    # sides: microSD, micro-USB, jacks
    for name, side, c, za, w, h, rnd, over, *_ in C.SIDES:
        if name == "microSD":
            box(0, 15.0, c - 7.0, c + 7.0, z, z + 1.9, M["steel_matte"], bevel=0.1)
            box(-0.01, 0.4, c - 5.5, c + 5.5, z + 0.5, z + 1.4, M["recess"], bevel=0)
        elif not rnd:      # micro-USB
            box(-over, 5.0, c - 3.75, c + 3.75, z, z + 2.7, M["steel"], bevel=0.3)
            box(-over - 0.01, -over + 0.6, c - 3.2, c + 3.2, z + 0.55, z + 2.15, M["recess"], bevel=0)
        else:              # 3.5 mm jack, nozzle overhanging the edge
            box(W - 12.0, W, c - 3.0, c + 3.0, z, z + 5.2, M["black"], bevel=0.3)
            cyl_x(W, W + over, c, z + za, 2.9, M["black"])
            cyl_x(W + over - 0.3, W + over + 0.01, c, z + za, 1.8, M["recess"], bevel=0)
    # vertical headers BAT, speakers
    for name, x0, x1, y0, y1, h, *_ in C.HEADERS:
        box(x0, x1, y0, y1, z, z + h, M["white"], bevel=0.2)
        box(x0 + 1.0, x1 - 1.0, y0 + 1.0, y1 - 1.0, z + h - 4.0, z + h + 0.01, M["recess"], bevel=0)
    # 6 x 6 buttons
    B = C.BUTTONS
    for i in range(len(B["names"])):
        x, y, s = B["x0"] + i * B["pitch"], B["y"], B["size"] / 2
        box(x - s, x + s, y - s, y + s, z, z + 3.3, M["black"], bevel=0.2)
        box(x - s + 0.2, x + s - 0.2, y - s + 0.2, y + s - 0.2, z + 3.3, z + 3.6, M["steel"], bevel=0.1)
        cylinder(x, y, z + 3.6, z + B["h"], 1.75, M["black"], bevel=0.3)
    # other top-side parts
    for name, x0, x1, y0, y1, h, *_ in C.TOP_PARTS:
        if name.startswith("LED D4"):
            box(x0, x1, y0, y1, z, z + h, M["led_green"], bevel=0.05)
        elif name.startswith("LED D1"):
            box(x0, x0 + 1.0, y0, y1, z, z + h, M["led_red"], bevel=0.05)
            box(x1 - 1.0, x1, y0, y1, z, z + h, M["white"], bevel=0.05)
        elif name.startswith("LED"):
            box(x0, x1, y0, y1, z, z + h, M["white"], bevel=0.05)
        elif name == "DIP":
            box(x0 + 0.7, x1 - 0.7, y0 + 2.0, y1 - 2.0, z, z + 2.6, M["red"], bevel=0.2)
            for k in range(5):
                xs = x0 + 1.9 + k * 2.54
                box(xs, xs + 1.0, y0 + 4.5, y0 + 6.8, z + 2.6, z + h, M["white"], bevel=0.1)
        elif name.startswith("GPIO") or name.startswith("JTAG"):
            rows = 2 if name.startswith("GPIO") else 1
            n = round((x1 - x0) / 2.54)
            box(x0, x1, y0, y1, z, z + 2.5, M["black"], bevel=0.2)
            for k in range(n):
                for r in range(rows):
                    px = x0 + 1.27 + k * 2.54
                    py = (y0 + y1) / 2 + (r - (rows - 1) / 2) * 2.54
                    box(px - 0.32, px + 0.32, py - 0.32, py + 0.32, z + 2.5, z + h, M["gold"], bevel=0.05)
    for name, x, y in C.MICS:
        cylinder(x, y, z, z + C.MIC_H - 0.2, C.MIC_D / 2, M["steel_matte"], bevel=0.3)
        cylinder(x, y, z + C.MIC_H - 0.2, z + C.MIC_H, C.MIC_D / 2 - 0.6, M["felt"], bevel=0)
    # a few ICs (codec, amplifiers, charger): black packages
    for x0, x1, y0, y1 in [(44.0, 49.0, 20.0, 25.0), (60.0, 63.0, 32.0, 35.0), (60.0, 63.0, 24.0, 27.0),
                           (10.0, 13.0, 30.0, 33.0), (50.0, 54.0, 46.0, 50.0)]:
        box(x0, x1, y0, y1, z, z + 1.0, M["black"], bevel=0.1)


board()


# ------------------------------------------------------------------ battery
# Flat 1S LiPo (604060 type: 6 x 40 x 60 mm, ~2000 mAh, with protection) stuck on
# the bottom plate with 1 mm adhesive foam. Under the board, the through-hole
# solder joints reach down 4 mm: 1 mm remains above the battery.
BAT_X0, BAT_X1, BAT_Y0, BAT_Y1 = 11.0, 71.0, 14.0, 54.0
BAT_T, FOAM = 6.0, 1.0


def battery():
    z0 = T_PLATE + FOAM
    z1 = z0 + BAT_T
    box(BAT_X0 + 2, BAT_X1 - 2, BAT_Y0 + 2, BAT_Y1 - 2, T_PLATE, z0, M["foam"], bevel=0.2)
    # pouch: body, then sealed head (protection circuit under Kapton) on the BAT side
    box(BAT_X0 + 4.0, BAT_X1, BAT_Y0, BAT_Y1, z0, z1, M["pouch"], bevel=1.4)
    box(BAT_X0 + 4.0 + 6, BAT_X1 - 6, BAT_Y0 + 5, BAT_Y1 - 5, z1, z1 + 0.06, M["label"], bevel=0)
    box(BAT_X0, BAT_X0 + 4.6, BAT_Y0 + 1.0, BAT_Y1 - 1.0, z0 + 1.2, z1 - 1.6, M["kapton"], bevel=0.5)


def battery_wires():
    """Red and black wires from the battery head to the plug of the BAT header (from above)."""
    name, x0, x1, y0, y1, h, *_ = [c for c in C.HEADERS if c[0] == "BAT"][0]
    zp = Z0 + h
    box(x0 + 0.9, x1 - 0.9, y0 + 0.9, y1 - 0.9, zp - 3.5, zp + 2.2, M["white"], bevel=0.3)  # JST plug
    zb = T_PLATE + FOAM + BAT_T / 2
    xm = (x0 + x1) / 2
    for dy, mat in ((-1.1, M["wire_black"]), (1.1, M["wire_red"])):   # BAT+ towards the back
        yw = (y0 + y1) / 2 + dy
        o = curve([(BAT_X0 + 1, yw + 3, zb), (BAT_X0 - 4, yw + 2, zb), (-3.0, yw, zb + 2),
                   (-3.5, yw, Z0 + 2), (-2.0, yw, zp + 3.6), (xm - 0.5, yw, zp + 3.2), (xm, yw, zp + 2.0)],
                  0.55, mat, n=16)
        ASSEMBLY.append(o)


# ------------------------------------------------------------------ cables
def curve(points, radius, mat, n=24):
    """Cable through the points (sampled Catmull-Rom), never below the table."""
    pts = [Vector(p) for p in points]
    ext = [pts[0] * 2 - pts[1]] + pts + [pts[-1] * 2 - pts[-2]]
    path = []
    for i in range(1, len(ext) - 2):
        p0, p1, p2, p3 = ext[i - 1], ext[i], ext[i + 1], ext[i + 2]
        for k in range(n):
            t = k / n
            path.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                               + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    path.append(pts[-1])
    floor = TABLE + radius + 0.05
    cu = bpy.data.curves.new("cable", "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = radius * MM
    cu.bevel_resolution = 6
    cu.use_fill_caps = True
    sp = cu.splines.new("POLY")
    sp.points.add(len(path) - 1)
    for sp_pt, p in zip(sp.points, path):
        sp_pt.co = (p.x * MM, p.y * MM, max(p.z, floor) * MM, 1)
    o = bpy.data.objects.new("cable", cu)
    bpy.context.collection.objects.link(o)
    o.data.materials.append(mat)
    return o


TABLE = -HEAD_H
CABLES = []


def cables():
    z = Z0
    # USB power (left side)
    usb = [c for c in C.SIDES if c[0] == "USB POWER"][0]
    c, za = usb[2], z + usb[3]
    CABLES.append(box(-0.5 - 5.5, -0.5, c - 3.4, c + 3.4, za - 0.9, za + 0.9, M["steel"], bevel=0.2, group=False))
    CABLES.append(box(-6.0 - 15.0, -6.0, c - 5.3, c + 5.3, za - 2.8, za + 2.8, M["cable"], bevel=1.2, group=False))
    CABLES.append(cyl_x(-27.0, -21.0, c, za, 2.0, M["cable"], group=False))
    s = TABLE + 1.65
    CABLES.append(curve([(-26, c, za), (-42, c - 2, za - 3), (-62, c - 8, s + 2), (-85, c - 14, s),
                         (-140, c - 5, s), (-220, c + 60, s), (-320, c + 200, s), (-450, c + 380, s)],
                        1.6, M["cable"]))
    # headphones (right side)
    jk = [c for c in C.SIDES if c[0] == "HEADPHONES"][0]
    c, za, over = jk[2], z + jk[3], jk[7]
    x = W + over
    CABLES.append(cyl_x(x, x + 4.0, c, za, 1.75, M["steel"], group=False))
    CABLES.append(cyl_x(x + 4.0, x + 17.0, c, za, 3.3, M["cable"], bevel=0.8, group=False))
    CABLES.append(cyl_x(x + 17.0, x + 22.0, c, za, 1.9, M["cable"], group=False))
    s = TABLE + 1.55
    CABLES.append(curve([(x + 21, c, za), (x + 36, c + 3, za - 3), (x + 52, c + 10, s + 2), (x + 70, c + 22, s),
                         (x + 100, c + 60, s), (x + 140, c + 140, s), (x + 200, c + 280, s), (x + 280, c + 450, s)],
                        1.5, M["cable"]))


cables()
battery()
battery_wires()

# ------------------------------------------------------------------ table, lights
bpy.ops.mesh.primitive_plane_add(size=1.2, location=(0.05, 0.05, TABLE * MM))
table = bpy.context.object
table.data.materials.append(wood())

world = bpy.data.worlds.new("world")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs["Color"].default_value = (0.78, 0.80, 0.84, 1)
bg.inputs["Strength"].default_value = 0.15


def light(name, type_, loc, energy, size=0.3, colour=(1, 1, 1), target=(0.041, 0.034, 0.012)):
    d = bpy.data.lights.new(name, type_)
    d.energy = energy
    d.color = colour
    if type_ == "AREA":
        d.size = size
    elif type_ == "SUN":
        d.angle = math.radians(4)
    o = bpy.data.objects.new(name, d)
    o.location = loc
    bpy.context.collection.objects.link(o)
    v = Vector(target) - Vector(loc)
    o.rotation_euler = v.to_track_quat("-Z", "Y").to_euler()
    return o


# Keep lights out of the camera's mirror direction: the black solder mask turns grey.
light("sun", "SUN", (-0.4, -0.2, 0.6), 1.2, colour=(1.0, 0.94, 0.86))
light("key", "AREA", (-0.45, 0.10, 0.30), 10, 0.35, (1.0, 0.97, 0.93))
light("rim", "AREA", (0.45, -0.05, 0.22), 4, 0.4, (0.85, 0.9, 1.0))

# ------------------------------------------------------------------ render
scene.render.engine = "CYCLES"
cy = scene.cycles
try:
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "METAL"
    prefs.get_devices()
    for dev in prefs.devices:
        dev.use = True
    cy.device = "GPU"
except Exception as e:  # noqa: BLE001
    print("GPU unavailable:", e)
cy.samples = 48 if PREVIEW else 160
cy.use_denoising = True
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
scene.render.resolution_x, scene.render.resolution_y = (900, 600) if PREVIEW else (1800, 1200)
scene.render.film_transparent = False

aim = bpy.data.objects.new("aim", None)
bpy.context.collection.objects.link(aim)


def camera(name, pos, look_at, focal, fstop=None):
    d = bpy.data.cameras.new(name)
    d.lens = focal
    d.clip_start = 0.005
    o = bpy.data.objects.new(name, d)
    bpy.context.collection.objects.link(o)
    o.location = Vector(pos)
    aim.location = Vector(look_at)
    v = Vector(look_at) - Vector(pos)
    o.rotation_euler = v.to_track_quat("-Z", "Y").to_euler()
    if fstop:
        d.dof.use_dof = True
        d.dof.focus_distance = v.length
        d.dof.aperture_fstop = fstop
    scene.camera = o
    return o


def render(name):
    scene.render.filepath = os.path.join(OUTPUT, name + ".png")
    bpy.ops.render.render(write_still=True)
    print("wrote", scene.render.filepath)


centre = (W / 2 * MM, D / 2 * MM, Z0 * MM)

# 1. three-quarter front-left view: engraving, open side, cables
camera("view", (centre[0] - 0.17, centre[1] - 0.27, 0.21), (centre[0] + 0.004, centre[1] - 0.004, 0.010), 70, 11)
render("scene")

# 2. front (button edge): standoff heights
camera("side", (centre[0] + 0.02, -0.40, 0.035), (centre[0], 0.0, 0.013), 120, 8)
render("scene_side")

# 3. left side, low angle, no cables (on battery): battery under the board and
#    its wires up to the BAT header
for o in CABLES:
    o.hide_render = True
camera("battery", (centre[0] - 0.24, centre[1] - 0.17, 0.075), (0.026, 0.030, 0.008), 85, 9)
render("scene_battery")

# 4. enclosure upside down (side B readable), no cables
pivot = bpy.data.objects.new("pivot", None)
bpy.context.collection.objects.link(pivot)
total_height = Z_PLATE_TOP + T_PLATE + HEAD_H
pivot.location = (W / 2 * MM, 0, (TABLE + (total_height - TABLE) / 2) * MM)
bpy.context.view_layer.update()
for o in ASSEMBLY:
    o.parent = pivot
    o.matrix_parent_inverse = pivot.matrix_world.inverted()
pivot.rotation_euler.y = math.pi
camera("bottom", (centre[0] - 0.05, centre[1] - 0.22, 0.25), (centre[0], centre[1] - 0.005, 0.012), 70, 11)
render("scene_bottom")
