"""Escena 3D estilo juguete para la serie viral de Pablo Knauth (fórmula "producto absurdo").
Todo gratuito: bpy (Cycles CPU) + recursos CC0 de Poly Haven (sfx/polyhaven.py, ~/.cache/polyhaven).
Personajes originales de cabeza grande (no copia de marcas/juegos). Producto genérico sin logotipos.

Uso (prueba de look):  python3 pk_toy3d.py --toma ancha|ella|el|freidora|panel --out f.png [--res 540] [--samples 32]
"""
import argparse, math, os, sys
import bpy
from mathutils import Vector

ap = argparse.ArgumentParser()
ap.add_argument("--toma", default="ancha")
ap.add_argument("--out", required=True)
ap.add_argument("--res", type=int, default=540)
ap.add_argument("--samples", type=int, default=32)
ap.add_argument("--panel", default="200°C", help="texto del display de la freidora")
a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])
PH = os.path.expanduser("~/.cache/polyhaven")

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = a.samples; sc.cycles.use_denoising = True
sc.render.resolution_x = a.res; sc.render.resolution_y = int(a.res * 16 / 9)
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Punchy"; sc.view_settings.exposure = -0.6

# ---------- materiales ----------
def mat(nombre, color, rough=0.5, metal=0.0, sss=0.0, emis=None, coat=0.0):
    m = bpy.data.materials.new(nombre); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1); b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if sss: b.inputs["Subsurface Weight"].default_value = sss; b.inputs["Subsurface Radius"].default_value = (0.4, 0.2, 0.1)
    if coat: b.inputs["Coat Weight"].default_value = coat
    if emis: b.inputs["Emission Color"].default_value = (*emis[0], 1); b.inputs["Emission Strength"].default_value = emis[1]
    return m

def mat_tex(nombre, carpeta, escala=1.0):
    m = bpy.data.materials.new(nombre); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (escala, escala, escala); nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    def img(arch, color=True):
        p = os.path.join(PH, "texture", carpeta, arch)
        if not os.path.exists(p): return None
        t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(p)
        if not color: t.image.colorspace_settings.name = "Non-Color"
        nt.links.new(mp.outputs["Vector"], t.inputs["Vector"]); return t
    d = img("Diffuse.jpg");  d and nt.links.new(d.outputs["Color"], b.inputs["Base Color"])
    r = img("Rough.jpg", False); r and nt.links.new(r.outputs["Color"], b.inputs["Roughness"])
    n = img("nor_gl.jpg", False)
    if n:
        nm = nt.nodes.new("ShaderNodeNormalMap"); nt.links.new(n.outputs["Color"], nm.inputs["Color"]); nt.links.new(nm.outputs["Normal"], b.inputs["Normal"])
    return m

def obj_activo(): return bpy.context.active_object
def asignar(o, m): o.data.materials.clear(); o.data.materials.append(m); return o
def suave(o, nivel=2):
    o.modifiers.new("sub", "SUBSURF").levels = nivel; o.modifiers["sub"].render_levels = nivel
    bpy.ops.object.shade_smooth(); return o

def caja(nombre, tam, pos, m, bisel=0.02):
    bpy.ops.mesh.primitive_cube_add(size=1, location=pos); o = obj_activo(); o.name = nombre; o.scale = tam
    bpy.ops.object.transform_apply(scale=True)
    if bisel: bv = o.modifiers.new("bisel", "BEVEL"); bv.width = bisel; bv.segments = 4
    return asignar(o, m)

def esfera(nombre, r, pos, m, esc=(1, 1, 1)):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=pos, segments=48, ring_count=24); o = obj_activo(); o.name = nombre
    o.scale = esc; bpy.ops.object.shade_smooth(); return asignar(o, m)

def cilindro(nombre, r, h, pos, m, rot=(0, 0, 0), v=48):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, location=pos, rotation=rot, vertices=v); o = obj_activo(); o.name = nombre
    bpy.ops.object.shade_smooth(); return asignar(o, m)

def importar(aid, pos, rot_z=0.0, esc=1.0):
    carpeta = os.path.join(PH, "model", aid)
    g = [f for f in os.listdir(carpeta) if f.endswith(".gltf")] if os.path.isdir(carpeta) else []
    if not g: return None
    antes = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=os.path.join(carpeta, g[0]))
    nuevos = [o for o in bpy.data.objects if o not in antes]
    raiz = bpy.data.objects.new(aid, None); sc.collection.objects.link(raiz)
    for o in nuevos:
        if o.parent is None: o.parent = raiz
    raiz.location = pos; raiz.rotation_euler = (0, 0, rot_z); raiz.scale = (esc, esc, esc); return raiz

# ---------- cocina ----------
M = {
    "pared": mat_tex("azulejo", "long_white_tiles", 1.6), "piso": mat_tex("piso", "laminate_floor_02", 0.6),
    "cubierta": mat_tex("marmol", "marble_01", 0.8), "gabinete": mat("gabinete", (0.07, 0.11, 0.22), 0.35, coat=0.3),
    "jaladera": mat("jaladera", (0.8, 0.8, 0.82), 0.2, 1.0), "piel": mat("piel", (0.86, 0.62, 0.47), 0.45, sss=0.15),
    "negro": mat("ojo", (0.01, 0.01, 0.01), 0.05), "blanco": mat("brillo", (1, 1, 1), 0.2, emis=((1, 1, 1), 2)),
    "boca": mat("boca", (0.55, 0.05, 0.07), 0.4), "rubor": mat("rubor", (0.95, 0.45, 0.45), 0.6),
    "pelo_ella": mat("pelo_ella", (0.23, 0.12, 0.07), 0.45, coat=0.4), "pelo_el": mat("pelo_el", (0.12, 0.08, 0.05), 0.5),
    "sueter": mat("sueter", (0.22, 0.30, 0.14), 0.85), "camisa": mat("camisa", (0.10, 0.17, 0.35), 0.7),
    "pantalon": mat("pantalon", (0.08, 0.08, 0.1), 0.8), "tel": mat("tel", (0.05, 0.05, 0.06), 0.15, coat=1.0),
    "pantalla": mat("pantalla", (0.3, 0.5, 1), 0.2, emis=((0.4, 0.6, 1.0), 3)),
}
caja("piso", (8, 8, 0.1), (0, 0, -0.05), M["piso"], 0)
caja("pared", (8, 0.1, 4), (0, 1.6, 2), M["pared"], 0)
caja("pared_izq", (0.1, 8, 4), (-3.2, 0, 2), M["pared"], 0)
caja("gabinete_bajo", (4.2, 0.62, 0.9), (0.3, 1.25, 0.45), M["gabinete"], 0.015)
caja("cubierta", (4.3, 0.7, 0.05), (0.3, 1.22, 0.925), M["cubierta"], 0.01)
caja("gabinete_alto", (4.2, 0.36, 0.8), (0.3, 1.38, 2.35), M["gabinete"], 0.015)
for i in range(5):
    x = -1.5 + i * 0.9
    caja(f"jal_b{i}", (0.22, 0.03, 0.025), (x, 0.92, 0.78), M["jaladera"], 0.008)
    caja(f"jal_a{i}", (0.025, 0.03, 0.22), (x + 0.3, 1.18, 2.1), M["jaladera"], 0.008)
cilindro("lampara_cable", 0.006, 1.2, (-0.4, 0.4, 3.4), M["negro"])
cilindro("lampara", 0.22, 0.25, (-0.4, 0.4, 2.75), mat("lampara", (0.1, 0.45, 0.35), 0.35, coat=0.5))
bpy.ops.object.light_add(type="POINT", location=(-0.4, 0.4, 2.55)); L = obj_activo(); L.data.energy = 120; L.data.color = (1, 0.85, 0.65); L.data.shadow_soft_size = 0.15
importar("wooden_cutting_board", (1.6, 1.25, 0.95), 0.3, 1.0)
importar("pot_enamel_01", (2.0, 1.3, 0.95), 0, 1.0)
importar("potted_plant_01", (-1.6, 1.3, 0.95), 0, 0.8)
importar("wooden_bowl_01", (1.2, 1.15, 0.95), 0, 1.0)

# ---------- freidora genérica (sin marca) ----------
def freidora(pos):
    p = Vector(pos); grupo = bpy.data.objects.new("freidora", None); sc.collection.objects.link(grupo); grupo.location = p
    cuerpo_m = mat("freidora", (0.006, 0.006, 0.008), 0.18, coat=1.0)
    partes = [
        caja("f_cuerpo", (0.34, 0.36, 0.40), (0, 0, 0.20), cuerpo_m, 0.07),
        caja("f_cajon", (0.30, 0.04, 0.20), (0, -0.18, 0.13), cuerpo_m, 0.03),
        caja("f_asa", (0.10, 0.08, 0.035), (0, -0.23, 0.14), mat("asa", (0.03, 0.03, 0.03), 0.4), 0.015),
        caja("f_panel", (0.22, 0.02, 0.09), (0, -0.175, 0.33), mat("panel", (0.0, 0.0, 0.0), 0.05, coat=1.0), 0.01),
    ]
    for o in partes: o.parent = grupo
    bpy.ops.object.text_add(location=(0, -0.187, 0.315)); t = obj_activo(); t.name = "f_display"
    t.data.body = a.panel; t.data.align_x = "CENTER"; t.data.size = 0.045; t.rotation_euler = (math.radians(90), 0, 0)
    asignar(t, mat("display", (1, 0.4, 0.1), 0.3, emis=((1.0, 0.35, 0.05), 6))); t.parent = grupo
    return grupo
FR = freidora((0.55, 1.2, 0.95))

# ---------- personajes juguete (originales) ----------
def personaje(nombre, pos, rot_z, pelo, ropa, mujer):
    g = bpy.data.objects.new(nombre, None); sc.collection.objects.link(g)
    hz = 1.62  # centro de la cabeza
    objs = [
        esfera(nombre + "_torso", 0.3, (0, 0, 1.06), M[ropa], (0.95, 0.8, 1.2)),
        suave(caja(nombre + "_piernas", (0.42, 0.3, 0.8), (0, 0, 0.42), M["pantalon"], 0.1), 1),
        esfera(nombre + "_cabeza", 0.34, (0, 0, hz), M["piel"], (1, 0.95, 1.0)),
        esfera(nombre + "_nariz", 0.045, (0, -0.335, hz - 0.03), M["piel"]),
        esfera(nombre + "_mano_d", 0.07, (0.3, -0.12, 0.98), M["piel"]),
        esfera(nombre + "_mano_i", 0.07, (-0.3, -0.12, 0.98), M["piel"]),
    ]
    for lado in (-1, 1):
        objs.append(esfera(f"{nombre}_ojo{lado}", 0.062, (0.12 * lado, -0.29, hz + 0.05), M["negro"], (1, 0.6, 1.2)))
        objs.append(esfera(f"{nombre}_brillo{lado}", 0.018, (0.12 * lado + 0.02, -0.33, hz + 0.08), M["blanco"]))
        objs.append(esfera(f"{nombre}_rubor{lado}", 0.05, (0.2 * lado, -0.27, hz - 0.07), M["rubor"], (1, 0.3, 0.6)))
        objs.append(caja(f"{nombre}_ceja{lado}", (0.09, 0.02, 0.018), (0.12 * lado, -0.3, hz + 0.16), M["pelo_el" if not mujer else "pelo_ella"], 0.008))
        objs.append(cilindro(f"{nombre}_brazo{lado}", 0.075, 0.42, (0.31 * lado, -0.06, 1.13), M[ropa], rot=(0.35, -0.3 * lado, 0), v=24))
    objs.append(esfera(nombre + "_boca", 0.05, (0, -0.31, hz - 0.13), M["boca"], (1.3, 0.4, 0.5)))
    # pelo: casquete + (mujer) melena larga
    objs.append(esfera(nombre + "_pelo", 0.365, (0, 0.05, hz + 0.05), M[pelo], (1.03, 1.0, 0.9) if mujer else (1.03, 1.0, 0.8)))
    if mujer:
        objs.append(suave(caja(nombre + "_melena", (0.76, 0.3, 0.85), (0, 0.16, hz - 0.3), M[pelo], 0.14), 2))
        for lado in (-1, 1):
            objs.append(suave(caja(f"{nombre}_mecha{lado}", (0.12, 0.2, 0.7), (0.3 * lado, -0.12, hz - 0.22), M[pelo], 0.05), 2))
        objs.append(esfera(nombre + "_fleco", 0.26, (0.1, -0.2, hz + 0.22), M[pelo], (1.25, 0.55, 0.45)))
    else:
        objs.append(esfera(nombre + "_copete", 0.2, (0.05, -0.2, hz + 0.25), M[pelo], (1.4, 0.6, 0.5)))
    for o in objs: o.parent = g
    g.location = pos; g.rotation_euler = (0, 0, rot_z); return g
ELLA = personaje("ella", (-0.7, -0.2, 0), math.radians(25), "pelo_ella", "sueter", True)
EL = personaje("el", (0.35, -0.55, 0), math.radians(-30), "pelo_el", "camisa", False)
tel = caja("tel", (0.09, 0.012, 0.17), (0.25, -0.75, 1.05), M["tel"], 0.01); tel.parent = EL
caja("tel_pant", (0.08, 0.002, 0.155), (0.25, -0.757, 1.05), M["pantalla"], 0.0).parent = EL

# ---------- luz y mundo ----------
hdr = os.path.join(PH, "hdri", "brown_photostudio_02")
w = bpy.data.worlds.new("mundo"); sc.world = w; w.use_nodes = True
if os.path.isdir(hdr):
    env = w.node_tree.nodes.new("ShaderNodeTexEnvironment"); env.image = bpy.data.images.load(os.path.join(hdr, os.listdir(hdr)[0]))
    w.node_tree.links.new(env.outputs["Color"], w.node_tree.nodes["Background"].inputs["Color"])
    w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.35
bpy.ops.object.light_add(type="AREA", location=(-1.5, -3.0, 3.0)); k = obj_activo(); k.data.energy = 600; k.data.size = 2.5
k.rotation_euler = (math.radians(55), 0, math.radians(-25))
bpy.ops.object.light_add(type="AREA", location=(2.5, -1.5, 2.2)); r = obj_activo(); r.data.energy = 250; r.data.size = 1.5; r.data.color = (0.8, 0.9, 1)
r.rotation_euler = (math.radians(60), 0, math.radians(50))

# ---------- cámara por toma ----------
TOMAS = {  # (posición, mira a, lente mm)
    "ancha": ((0.0, -4.2, 1.6), (-0.1, 0.4, 1.25), 28),
    "ella": ((0.0, -2.3, 1.55), (-0.7, -0.2, 1.5), 55),
    "el": ((-0.5, -2.5, 1.5), (0.35, -0.55, 1.45), 55),
    "freidora": ((0.9, 0.35, 1.25), (0.55, 1.2, 1.1), 40),
    "panel": ((0.55, 0.62, 1.28), (0.55, 1.02, 1.27), 70),
}
pos, mira, lente = TOMAS[a.toma]
bpy.ops.object.camera_add(location=pos); cam = obj_activo(); sc.camera = cam; cam.data.lens = lente
d = Vector(mira) - Vector(pos); cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
cam.data.dof.use_dof = a.toma != "ancha"; cam.data.dof.focus_distance = d.length; cam.data.dof.aperture_fstop = 2.8
sc.render.filepath = a.out; bpy.ops.render.render(write_still=True)
print("LISTO", a.out)
