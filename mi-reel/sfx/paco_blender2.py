"""Joyería Paco .925 — v2 (dic 2026): tomas 3D a pantalla completa, realistas y de marca.

Diferencias con paco_blender.py (v1, pieza recortada con alfa):
- Escena de marca: piso negro brillante con reflejo, fondo curvo oscuro y destellos DORADOS desenfocados (bokeh)
  → identidad negro / dorado / plata reconocible en cada toma.
- Plata con microrayado (bump), brillo de estudio (tiras de luz + luz dorada de contorno) y oxidación realista:
  irregular (ruido), más oscura en los huecos (AO) y con tonos dorado→café→negro azulado. --oxido 0..1 o animada.
- Cámara de cine con profundidad de campo: acercamiento, órbita, macro, subida.

  python3 -I paco_blender2.py --pieza cadena --toma acercar --frames 0 89 --n 90 --out DIR
        [--oxido 0] [--oxido-fin 1] [--res 1080] [--samples 48]
Piezas: cadena | anillo | duo (cadena + anillo) | barra (plata pura que se dobla vs .925, ver --doblar)
Tomas: acercar | orbita | macro | subir | fija
Salida JPG 1080×1920 (sin alfa: el fondo es parte de la toma).
"""
import argparse, math, os, sys
import bpy
from mathutils import Vector

ap = argparse.ArgumentParser()
ap.add_argument("--pieza", default="cadena")
ap.add_argument("--toma", default="acercar")
ap.add_argument("--frames", nargs=2, type=int, default=[0, 0])
ap.add_argument("--n", type=int, default=90, help="duración de la toma en fotogramas (para el movimiento)")
ap.add_argument("--out", required=True)
ap.add_argument("--res", type=int, default=1080, help="ancho; alto = 16/9")
ap.add_argument("--samples", type=int, default=48)
ap.add_argument("--oxido", type=float, default=0.0)
ap.add_argument("--oxido-fin", type=float, default=None)
ap.add_argument("--blend", default="")
a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.device = "CPU"
sc.cycles.samples = a.samples
sc.cycles.use_adaptive_sampling = True
sc.cycles.adaptive_threshold = 0.02
sc.cycles.use_denoising = True
sc.render.use_persistent_data = True  # no reconstruye la escena en cada fotograma
sc.cycles.max_bounces = 6
sc.cycles.glossy_bounces = 4
sc.cycles.diffuse_bounces = 2
sc.cycles.transmission_bounces = 2
sc.cycles.caustics_reflective = False
sc.cycles.caustics_refractive = False
sc.render.resolution_x = a.res
sc.render.resolution_y = int(a.res * 16 / 9)
sc.render.image_settings.file_format = "JPEG"
sc.render.image_settings.quality = 93
sc.view_settings.view_transform = "AgX"
sc.view_settings.look = "AgX - Medium High Contrast"
sc.render.fps = 30

GOLD = (0.83, 0.62, 0.21)


# ---------------- materiales ----------------
def mat_plata():
    m = bpy.data.materials.new("plata")
    m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links
    b = N["Principled BSDF"]
    b.inputs["Metallic"].default_value = 1.0
    # oxidación: máscara = ruido + huecos (AO) contra un umbral controlado por "oxido"
    tc = N.new("ShaderNodeTexCoord")
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 6.0; nz.inputs["Detail"].default_value = 8.0
    L.new(tc.outputs["Object"], nz.inputs["Vector"])
    geo = N.new("ShaderNodeNewGeometry")  # cara interior del eslabón (normal hacia el centro del toro) ≈ huecos
    inv = N.new("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 1.0
    pt = N.new("ShaderNodeMapRange"); pt.inputs["From Min"].default_value = 0.42; pt.inputs["From Max"].default_value = 0.58
    L.new(geo.outputs["Pointiness"], pt.inputs["Value"]); L.new(pt.outputs["Result"], inv.inputs[1])
    mix = N.new("ShaderNodeMath"); mix.operation = "MULTIPLY_ADD"; mix.inputs[1].default_value = 0.9
    L.new(inv.outputs[0], mix.inputs[0]); L.new(nz.outputs["Fac"], mix.inputs[2])  # (1-AO)*0.9 + ruido
    thr = N.new("ShaderNodeValue"); thr.name = "oxido"; thr.outputs[0].default_value = a.oxido
    # máscara = smoothstep(1.35 - 1.6*oxido)
    lo = N.new("ShaderNodeMath"); lo.operation = "MULTIPLY_ADD"; lo.inputs[1].default_value = -1.6; lo.inputs[2].default_value = 1.35
    L.new(thr.outputs[0], lo.inputs[0])
    mr = N.new("ShaderNodeMapRange"); mr.interpolation_type = "SMOOTHSTEP"
    L.new(mix.outputs[0], mr.inputs["Value"]); L.new(lo.outputs[0], mr.inputs["From Min"])
    hi = N.new("ShaderNodeMath"); hi.operation = "ADD"; hi.inputs[1].default_value = 0.35
    L.new(lo.outputs[0], hi.inputs[0]); L.new(hi.outputs[0], mr.inputs["From Max"])
    # color del sulfuro: dorado → café → negro azulado según profundidad de la máscara
    ramp = N.new("ShaderNodeValToRGB"); el = ramp.color_ramp.elements
    el[0].position, el[0].color = 0.0, (0.93, 0.93, 0.95, 1)
    el[1].position, el[1].color = 1.0, (0.035, 0.036, 0.045, 1)
    for p, c in [(0.18, (0.78, 0.62, 0.35, 1)), (0.42, (0.33, 0.21, 0.12, 1)), (0.7, (0.09, 0.08, 0.1, 1))]:
        e = el.new(p); e.color = c
    L.new(mr.outputs["Result"], ramp.inputs[0]); L.new(ramp.outputs[0], b.inputs["Base Color"])
    rr = N.new("ShaderNodeMapRange")
    rr.inputs["To Min"].default_value = 0.075; rr.inputs["To Max"].default_value = 0.42
    L.new(mr.outputs["Result"], rr.inputs["Value"]); L.new(rr.outputs["Result"], b.inputs["Roughness"])
    # microrayado
    sc_ = N.new("ShaderNodeTexNoise"); sc_.inputs["Scale"].default_value = 900.0; sc_.inputs["Detail"].default_value = 2.0
    stretch = N.new("ShaderNodeMapping"); stretch.inputs["Scale"].default_value = (1.0, 40.0, 1.0)
    L.new(tc.outputs["Object"], stretch.inputs["Vector"]); L.new(stretch.outputs[0], sc_.inputs["Vector"])
    bump = N.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.035; bump.inputs["Distance"].default_value = 0.002
    L.new(sc_.outputs["Fac"], bump.inputs["Height"]); L.new(bump.outputs["Normal"], b.inputs["Normal"])
    return m


def mat_emit(color, s):
    m = bpy.data.materials.new("emit"); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    e = nt.nodes.new("ShaderNodeEmission"); e.inputs["Color"].default_value = (*color, 1); e.inputs["Strength"].default_value = s
    o = nt.nodes.new("ShaderNodeOutputMaterial"); nt.links.new(e.outputs[0], o.inputs[0])
    return m


PLATA = mat_plata()


# ---------------- piezas ----------------
def eslabon(loc, rot, R=0.17, r=0.046, sx=1.45, parent=None):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, major_segments=56, minor_segments=24, location=loc)
    o = bpy.context.object; o.scale = (sx, 1, 1)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bpy.ops.object.shade_smooth(); o.rotation_euler = rot
    o.data.materials.append(PLATA)
    if parent: o.parent = parent
    return o


def cadena(parent, A=1.75, B=1.55, N=30):
    for i in range(N):
        t = i / N * 2 * math.pi
        p = Vector((math.cos(t) * A, math.sin(t) * B, 0.0))
        tan = Vector((-math.sin(t) * A, math.cos(t) * B, 0)).normalized()
        eslabon(p, (math.pi / 2 if i % 2 else 0, 0, math.atan2(tan.y, tan.x)), parent=parent)


def anillo(parent, loc=(0, 0, 0), scale=1.0):
    bpy.ops.mesh.primitive_torus_add(major_radius=1.0, minor_radius=0.2, major_segments=180, minor_segments=56, location=loc)
    o = bpy.context.object; o.scale = (scale, scale, 2.4 * scale)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bpy.ops.object.shade_smooth(); o.data.materials.append(PLATA)
    bpy.ops.object.text_add(location=(loc[0], loc[1] - 1.2 * scale, loc[2]), rotation=(math.radians(90), 0, 0))
    tx = bpy.context.object; tx.data.body = "925"; tx.data.align_x = tx.data.align_y = "CENTER"
    tx.data.size = 0.34 * scale; tx.data.extrude = 0.08 * scale
    bpy.ops.object.convert(target="MESH")
    md = o.modifiers.new("grabado", "BOOLEAN"); md.operation = "DIFFERENCE"; md.object = tx
    tx.hide_render = tx.hide_viewport = True
    o.parent = parent; tx.parent = parent
    return o


root = bpy.data.objects.new("pieza", None); bpy.context.collection.objects.link(root)
FOCUS = Vector((0, 0, 0.9))
if a.pieza == "cadena":
    c = bpy.data.objects.new("cad", None); bpy.context.collection.objects.link(c); c.parent = root
    cadena(c); c.location = (0, 0, 0.17 + 0.046)
    FOCUS = Vector((0, -0.2, 0.2))
elif a.pieza == "anillo":
    r = anillo(root); root.location = (0, 0, 0.48 * 1.0 + 0.0); root.rotation_euler = (math.radians(0), 0, math.radians(-8))
    root.location = (0, 0, 0.5)
    FOCUS = Vector((0, -1.15, 0.5))
elif a.pieza == "duo":
    c = bpy.data.objects.new("cad", None); bpy.context.collection.objects.link(c); c.parent = root
    cadena(c); c.location = (0.0, 0.5, 0.17 + 0.046)
    rg = bpy.data.objects.new("rg", None); bpy.context.collection.objects.link(rg); rg.parent = root
    anillo(rg, scale=0.55); rg.location = (0.0, -0.9, 0.55 * 0.48 + 0.02); rg.rotation_euler = (0, 0, math.radians(-10))
    FOCUS = Vector((0, -0.6, 0.25))

# ---------------- estudio de marca ----------------
bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, 0))
piso = bpy.context.object
mp = bpy.data.materials.new("piso"); mp.use_nodes = True
pb = mp.node_tree.nodes["Principled BSDF"]
pb.inputs["Base Color"].default_value = (0.006, 0.006, 0.007, 1)
pb.inputs["Roughness"].default_value = 0.2
pb.inputs["Specular IOR Level"].default_value = 0.18  # reflejo suave, sin manchas de las luces
piso.data.materials.append(mp)
# fondo curvo (ciclorama) gris carbón cálido
bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 14, 9))
fondo = bpy.context.object; fondo.scale = (60, 20, 1); fondo.rotation_euler = (math.radians(90), 0, 0)
mf = bpy.data.materials.new("fondo"); mf.use_nodes = True
mf.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.018, 0.016, 0.014, 1)
mf.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.9
fondo.data.materials.append(mf)
# (los destellos dorados de fondo se componen en Remotion)


def area(name, loc, size, power, color=(1, 1, 1), look=(0, 0, 0.3), shape="RECTANGLE", sy=None):
    ld = bpy.data.lights.new(name, "AREA"); ld.energy = power; ld.color = color
    ld.shape = shape; ld.size = size; ld.size_y = sy if sy else size
    o = bpy.data.objects.new(name, ld); bpy.context.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return o


area("key", (4.5, -4.0, 6.0), 4.0, 1600, sy=1.2)       # tira: reflejo largo
area("fill", (-5.5, -3.0, 3.5), 5.0, 520)
area("top", (0, 0.5, 8.0), 3.0, 900)
area("rim_oro", (-3.5, 7.0, 3.2), 3.0, 900, color=(1.0, 0.72, 0.36))  # contorno dorado = sello de marca
area("rim", (4.0, 6.5, 2.6), 2.5, 700)
area("tira", (-1.5, -5.5, 4.5), 6.0, 650, sy=0.35)     # línea blanca nítida sobre el metal
w = bpy.data.worlds.new("mundo"); w.use_nodes = True
wn = w.node_tree
tc_ = wn.nodes.new("ShaderNodeTexCoord"); sx_ = wn.nodes.new("ShaderNodeSeparateXYZ"); cr = wn.nodes.new("ShaderNodeValToRGB")
el_ = cr.color_ramp.elements
el_[0].position, el_[0].color = 0.0, (0.004, 0.004, 0.005, 1)
el_[1].position, el_[1].color = 1.0, (0.02, 0.02, 0.022, 1)
for p_, c_ in [(0.46, (0.01, 0.01, 0.011, 1)), (0.5, (0.42, 0.42, 0.44, 1)), (0.53, (0.75, 0.74, 0.72, 1)), (0.58, (0.08, 0.08, 0.085, 1))]:
    e_ = el_.new(p_); e_.color = c_
wn.links.new(tc_.outputs["Generated"], sx_.inputs[0]); wn.links.new(sx_.outputs["Z"], cr.inputs[0])
wn.links.new(cr.outputs[0], wn.nodes["Background"].inputs[0])
# el mundo solo se ve en reflejos del metal, no en el fondo de cámara ni en el piso difuso
w.cycles_visibility.camera = False if hasattr(w, "cycles_visibility") else None
sc.world = w

# ---------------- cámara ----------------
cd = bpy.data.cameras.new("cam"); cam = bpy.data.objects.new("cam", cd)
bpy.context.collection.objects.link(cam); sc.camera = cam
cd.dof.use_dof = True
cd.dof.aperture_blades = 7


def ease(u):
    return u * u * (3 - 2 * u)


def pose(f):
    u = ease(min(1.0, max(0.0, f / max(1, a.n - 1))))
    tgt = FOCUS.copy()
    if a.toma == "acercar":      # dolly-in lento hacia la pieza, ligera bajada
        d = 11.0 - 3.4 * u; ang = math.radians(-12 + 10 * u); el = math.radians(38 - 8 * u); lens = 40; fs = 2.0
    elif a.toma == "orbita":     # medio giro alrededor
        d = 10.0; ang = math.radians(-55 + 110 * u); el = math.radians(34); lens = 42; fs = 2.2
    elif a.toma == "macro":      # muy cerca, recorre la superficie
        d = 7.5 - 1.2 * u; ang = math.radians(-24 + 26 * u); el = math.radians(14); lens = 85; fs = 1.8
        tgt = FOCUS + Vector((0.25 - 0.5 * u, 0, 0))
    elif a.toma == "subir":      # sube desde el ras del piso (reflejo) a vista 3/4
        d = 10.0; ang = math.radians(8); el = math.radians(6 + 30 * u); lens = 42; fs = 2.2
    else:
        d = 10.0; ang = math.radians(-8); el = math.radians(32); lens = 42; fs = 2.2
    pos = tgt + Vector((math.sin(ang) * math.cos(el) * d, -math.cos(ang) * math.cos(el) * d, math.sin(el) * d))
    return pos, tgt, lens, fs


if a.blend:
    bpy.ops.wm.save_as_mainfile(filepath=a.blend)

os.makedirs(a.out, exist_ok=True)
ox = PLATA.node_tree.nodes["oxido"].outputs[0]
for f in range(a.frames[0], a.frames[1] + 1):
    pos, tgt, lens, fs = pose(f)
    cam.location = pos
    cam.rotation_euler = (tgt - pos).to_track_quat("-Z", "Y").to_euler()
    cd.lens = lens; cd.dof.aperture_fstop = fs; cd.dof.focus_distance = (tgt - pos).length
    if a.oxido_fin is not None:
        ox.default_value = a.oxido + (a.oxido_fin - a.oxido) * ease(f / max(1, a.n - 1))
    sc.render.filepath = os.path.join(a.out, f"{f:04d}.jpg")
    bpy.ops.render.render(write_still=True)
    print("frame", f, flush=True)
