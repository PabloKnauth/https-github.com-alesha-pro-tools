"""Joyería Paco Plata: piezas de plata en Blender (bpy) con iluminación de estudio.

Renderiza secuencias PNG con alfa para componer en Remotion (src/PacoPlata.tsx).
  python3 paco_blender.py --pieza cadena --estado limpia --frames 0 119 --out DIR [--res 1080] [--samples 48]
Piezas: cadena (pulsera de eslabón rolo; --dije añade corazón), anillo (anillo con grabado 925),
        lingote (barra de plata .925). Estados: limpia | negra (sulfuro de plata).
Mismo modelo y cámara en ambos estados → en Remotion se funden por opacidad (la pieza no cambia de forma).
"""
import argparse
import math
import sys

import bpy
from mathutils import Vector

ap = argparse.ArgumentParser()
ap.add_argument("--pieza", default="cadena")
ap.add_argument("--estado", default="limpia")
ap.add_argument("--frames", nargs=2, type=int, default=[0, 0])
ap.add_argument("--nframes", type=int, default=120, help="frames por vuelta completa")
ap.add_argument("--out", required=True)
ap.add_argument("--res", type=int, default=1080)
ap.add_argument("--samples", type=int, default=48)
ap.add_argument("--blend", default="")
ap.add_argument("--dije", action="store_true", help="dije de corazón (la cara plana refleja oscuro; por defecto sin dije)")
ap.add_argument("--modo", default="vaiven", help="vaiven (±amp, bucle perfecto) | giro (vuelta completa)")
ap.add_argument("--amp", type=float, default=26.0, help="grados del vaivén")
a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.device = "CPU"
sc.cycles.samples = a.samples
sc.cycles.use_denoising = True
sc.cycles.max_bounces = 8
sc.cycles.glossy_bounces = 6
sc.render.film_transparent = True
sc.render.resolution_x = sc.render.resolution_y = a.res
sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_mode = "RGBA"
sc.view_settings.view_transform = "AgX"
sc.view_settings.look = "AgX - Medium High Contrast"


def mat_silver(estado):
    m = bpy.data.materials.new("plata_" + estado)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Metallic"].default_value = 1.0
    if estado == "negra":
        b.inputs["Base Color"].default_value = (0.075, 0.066, 0.058, 1)
        b.inputs["Roughness"].default_value = 0.34
    else:
        b.inputs["Base Color"].default_value = (0.93, 0.93, 0.95, 1)
        b.inputs["Roughness"].default_value = 0.09
    return m


MAT = mat_silver(a.estado)


def link(name, loc, rot, R=0.17, r=0.045, sx=1.45):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, major_segments=48, minor_segments=20, location=loc, rotation=rot)
    o = bpy.context.object
    o.name = name
    o.scale = (sx, 1, 1)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bpy.ops.object.shade_smooth()
    o.data.materials.append(MAT)
    return o


def heart(loc):
    # Corazón por curva bezier extruida con bisel (dije).
    cu = bpy.data.curves.new("corazon", "CURVE")
    cu.dimensions = "2D"
    sp = cu.splines.new("BEZIER")
    pts = [(0, -1), (1.05, 0.28), (0, 0.56), (-1.05, 0.28)]
    hl = [((-0.35, -0.62), (0.35, -0.62)), ((1.05, -0.32), (1.05, 0.85)), ((0.25, 0.95), (-0.25, 0.95)), ((-1.05, 0.85), (-1.05, -0.32))]
    sp.bezier_points.add(len(pts) - 1)
    for p, (x, y), (h1, h2) in zip(sp.bezier_points, pts, hl):
        p.co = (x, y, 0)
        p.handle_left_type = p.handle_right_type = "FREE"
        p.handle_left = (*h1, 0)
        p.handle_right = (*h2, 0)
    sp.use_cyclic_u = True
    cu.fill_mode = "BOTH"
    cu.extrude = 0.12
    cu.bevel_depth = 0.12
    cu.bevel_resolution = 8
    cu.resolution_u = 24
    o = bpy.data.objects.new("corazon", cu)
    bpy.context.collection.objects.link(o)
    o.location = loc
    o.scale = (0.36, 0.36, 0.36)
    o.rotation_euler = (math.radians(80), 0, 0)  # 10° hacia arriba: la cara refleja la banda clara del horizonte
    o.data.materials.append(MAT)
    # A malla con suavizado por ángulo: la cara plana del dije refleja como espejo (normales limpias).
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.convert(target="MESH")
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.remove_doubles(threshold=0.0005)
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.ops.object.shade_auto_smooth(angle=math.radians(35))
    return o


root = bpy.data.objects.new("pieza", None)
bpy.context.collection.objects.link(root)

if a.pieza == "cadena":
    N, A, B = 28, 1.75, 1.55
    for i in range(N):
        t = i / N * 2 * math.pi
        p = Vector((math.cos(t) * A, math.sin(t) * B, 0))
        tan = Vector((-math.sin(t) * A, math.cos(t) * B, 0)).normalized()
        yaw = math.atan2(tan.y, tan.x)
        o = link(f"e{i}", p, (math.pi / 2 if i % 2 else 0, 0, 0))
        o.rotation_euler = (math.pi / 2 if i % 2 else 0, 0, yaw)
        o.parent = root
    TILT = math.radians(58)
    root.rotation_euler = (TILT, 0, 0)
    # Dije colgando en vertical (en el espacio del giro, no inclinado con la cadena) frente al eslabón delantero.
    fy, fz = -B * math.cos(TILT), -B * math.sin(TILT)
    COLGANTE = [] if not a.dije else [link("argolla", (0, fy, fz - 0.2), (0, 0, 0), R=0.11, r=0.034, sx=1.0), heart((0, fy, fz - 0.68))]
    if COLGANTE:
        COLGANTE[0].rotation_euler = (0, math.pi / 2, 0)
elif a.pieza == "anillo":
    # Argolla ancha acostada (eje vertical); el sello "925" grabado en la cara exterior que mira a cámara.
    bpy.ops.mesh.primitive_torus_add(major_radius=1.0, minor_radius=0.2, major_segments=160, minor_segments=48)
    o = bpy.context.object
    o.scale = (1, 1, 2.4)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bpy.ops.object.shade_smooth()
    o.data.materials.append(MAT)
    o.parent = root
    bpy.ops.object.text_add(location=(0, -1.2, 0), rotation=(math.radians(90), 0, 0))
    tx = bpy.context.object
    tx.data.body = "925"
    tx.data.align_x = tx.data.align_y = "CENTER"
    tx.data.size = 0.34
    tx.data.extrude = 0.08
    bpy.ops.object.convert(target="MESH")
    mod = o.modifiers.new("grabado", "BOOLEAN")
    mod.operation = "DIFFERENCE"
    mod.object = tx
    tx.hide_render = True
    tx.hide_viewport = True
    root.rotation_euler = (math.radians(14), 0, 0)
elif a.pieza == "lingote":
    bpy.ops.mesh.primitive_cube_add(size=1)
    o = bpy.context.object
    o.scale = (2.4, 1.1, 0.45)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bv = o.modifiers.new("bisel", "BEVEL")
    bv.width = 0.12
    bv.segments = 6
    bpy.ops.object.shade_smooth()
    o.data.materials.append(MAT)
    o.parent = root
    root.rotation_euler = (math.radians(35), 0, 0)

# Giro: un empty que gira la pieza sobre el eje vertical; el ángulo se fija por fotograma al renderizar.
spin = bpy.data.objects.new("giro", None)
bpy.context.collection.objects.link(spin)
root.parent = spin
for o in globals().get("COLGANTE", []):
    o.parent = spin


def angulo(f):
    u = f / a.nframes
    return 2 * math.pi * u if a.modo == "giro" else math.radians(a.amp) * math.sin(2 * math.pi * u)


# Estudio: softboxes emisivos (reflejos largos en el metal) + mundo gris suave.
def softbox(name, loc, size, power, look=(0, 0, 0)):
    bpy.ops.mesh.primitive_plane_add(size=1, location=loc)
    o = bpy.context.object
    o.name = name
    o.scale = size
    d = Vector(look) - Vector(loc)
    o.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = power
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(em.outputs[0], out.inputs[0])
    o.data.materials.append(m)
    o.visible_camera = False
    return o


softbox("key", (3.5, -3.0, 4.0), (3, 6, 1), 6.0)
softbox("fill", (-4.0, -2.0, 2.0), (2, 5, 1), 2.5)
softbox("rim", (0, 4.5, 3.0), (6, 1.2, 1), 5.0)
softbox("top", (0, 0, 6.0), (4, 4, 1), 2.0)
# Frontal grande detrás de cámara: las caras planas (dije, grabado) reflejan luz y no el negro del estudio.
softbox("frente", (1.2, -17.0, 3.5), (9, 5, 1), 1.6, look=(0, 0, -0.5))
w = bpy.data.worlds.new("mundo")
w.use_nodes = True
nt = w.node_tree
tc = nt.nodes.new("ShaderNodeTexCoord")
sx = nt.nodes.new("ShaderNodeSeparateXYZ")
cr = nt.nodes.new("ShaderNodeValToRGB")  # banda clara en el horizonte = reflejo clásico de plata pulida
el = cr.color_ramp.elements
el[0].position, el[0].color = 0.0, (0.02, 0.02, 0.022, 1)
el[1].position, el[1].color = 1.0, (0.10, 0.10, 0.11, 1)
for pos, c in [(0.38, (0.05, 0.05, 0.055, 1)), (0.45, (0.55, 0.55, 0.58, 1)), (0.51, (0.9, 0.9, 0.93, 1)), (0.58, (0.3, 0.3, 0.32, 1)), (0.7, (0.06, 0.06, 0.065, 1))]:
    e = el.new(pos)
    e.color = c
nt.links.new(tc.outputs["Generated"], sx.inputs[0])
nt.links.new(sx.outputs["Z"], cr.inputs[0])
nt.links.new(cr.outputs[0], nt.nodes["Background"].inputs[0])
sc.world = w

cam_d = bpy.data.cameras.new("cam")
cam_d.lens = 85
cam = bpy.data.objects.new("cam", cam_d)
bpy.context.collection.objects.link(cam)
cam.location = (0, -12.5, 2.0)
cam.rotation_euler = (Vector((0, 0, -0.45)) - cam.location).to_track_quat("-Z", "Y").to_euler()
sc.camera = cam

if a.blend:
    bpy.ops.wm.save_as_mainfile(filepath=a.blend)

import os

os.makedirs(a.out, exist_ok=True)
for f in range(a.frames[0], a.frames[1] + 1):
    sc.frame_set(f)
    spin.rotation_euler = (0, 0, angulo(f))
    sc.render.filepath = os.path.join(a.out, f"{f:04d}.png")
    bpy.ops.render.render(write_still=True)
    print("frame", f, flush=True)
