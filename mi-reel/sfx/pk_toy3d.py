"""Escena 3D estilo juguete para la serie viral de Pablo Knauth (fórmula "producto absurdo").
Todo gratuito: bpy (Cycles CPU) + recursos CC0 de Poly Haven (sfx/polyhaven.py, ~/.cache/polyhaven).
Personajes originales de cabeza grande (no copia de marcas/juegos). Producto con el diseño de la ficha, sin logotipos.

Renderiza fotogramas clave (poses) que luego anima Remotion (empuje de cámara, rebote, etiquetas, globos):
  python3 pk_toy3d.py --plano plano.json --outdir dir [--res 1080] [--samples 24] [--solo id1,id2]
plano.json: [{"id":"s01","cam":[[x,y,z],[mx,my,mz],lente],"f":2.8,
              "ella":{"expr":"sonrisa|habla|o|triste|enojo|picara","mira":[x,y,z],"mano_d":[x,y,z],"tel":true,"ver":true},
              "el":{...igual...,"sudor":true},
              "fr":{"display":"200°C  05","abierta":0.0,"luz":true,"contenido":"vacio|papas|tel|pollo","dedo":false,"brillo":false,"ver":true},
              "ancla":[x,y,z], "transparente":false}]
"ancla" (con --anim) escribe <carpeta>.ancla.json: por cuadro [u, v, ancho de 1 m en pantalla] para pegar encima en 2D
la foto recortada de un producto real (plantilla rápida, pk_rapido.py). "fr":{"ver":false} quita la freidora 3D.
"""
import argparse, json, math, os, sys
import bpy
from mathutils import Vector

ap = argparse.ArgumentParser()
ap.add_argument("--plano", required=True)
ap.add_argument("--outdir", required=True)
ap.add_argument("--res", type=int, default=1080)
ap.add_argument("--samples", type=int, default=24)
ap.add_argument("--solo", default="")
ap.add_argument("--anim", default="", help="montaje.json: anima cada plano (stop-motion) con los tiempos de la voz")
ap.add_argument("--voz", default="", help="voz.json (tiempos por palabra) para --anim")
ap.add_argument("--fps", type=int, default=12)
a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])
PH = os.path.expanduser("~/.cache/polyhaven")

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = a.samples; sc.cycles.use_denoising = True
sc.cycles.max_bounces = int(os.environ.get("PK_BOUNCES", 6)); sc.cycles.transparent_max_bounces = 4
sc.render.resolution_x = a.res; sc.render.resolution_y = int(round(a.res * 16 / 9))
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Punchy"; sc.view_settings.exposure = -0.5

# ---------- utilidades ----------
def mat(nombre, color, rough=0.5, metal=0.0, sss=0.0, emis=None, coat=0.0, alpha=1.0):
    m = bpy.data.materials.new(nombre); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1); b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if sss: b.inputs["Subsurface Weight"].default_value = sss; b.inputs["Subsurface Radius"].default_value = (0.4, 0.2, 0.1)
    if coat: b.inputs["Coat Weight"].default_value = coat
    if emis: b.inputs["Emission Color"].default_value = (*emis[0], 1); b.inputs["Emission Strength"].default_value = emis[1]
    if alpha < 1: b.inputs["Alpha"].default_value = alpha
    return m

def mat_tex(nombre, carpeta, escala=1.0, tinte=None):
    m = bpy.data.materials.new(nombre); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (escala, escala, escala); nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    def img(arch, color=True):
        p = os.path.join(PH, "texture", carpeta, arch)
        if not os.path.exists(p): return None
        t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(p)
        if not color: t.image.colorspace_settings.name = "Non-Color"
        nt.links.new(mp.outputs["Vector"], t.inputs["Vector"]); return t
    d = img("Diffuse.jpg")
    if d:
        if tinte:
            mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs["Factor"].default_value = 1
            nt.links.new(d.outputs["Color"], mx.inputs["A"]); mx.inputs["B"].default_value = (*tinte, 1)
            nt.links.new(mx.outputs["Result"], b.inputs["Base Color"])
        else: nt.links.new(d.outputs["Color"], b.inputs["Base Color"])
    r = img("Rough.jpg", False); r and nt.links.new(r.outputs["Color"], b.inputs["Roughness"])
    n = img("nor_gl.jpg", False)
    if n:
        nm = nt.nodes.new("ShaderNodeNormalMap"); nt.links.new(n.outputs["Color"], nm.inputs["Color"]); nt.links.new(nm.outputs["Normal"], b.inputs["Normal"])
    return m

def mat_brillos(nombre):  # antiadherente oscuro con destellos (recubrimiento tipo diamante)
    m = mat(nombre, (0.05, 0.05, 0.055), 0.35, 0.6); nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    vo = nt.nodes.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 260
    ra = nt.nodes.new("ShaderNodeValToRGB"); ra.color_ramp.elements[0].position = 0.0; ra.color_ramp.elements[1].position = 0.06
    ra.color_ramp.elements[0].color = (1, 1, 1, 1); ra.color_ramp.elements[1].color = (0, 0, 0, 1)
    nt.links.new(vo.outputs["Distance"], ra.inputs["Fac"]); nt.links.new(ra.outputs["Color"], b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = 3.0
    return m

def act(): return bpy.context.active_object
def asignar(o, m): o.data.materials.clear(); o.data.materials.append(m); return o
def suave(o, nivel=2):
    md = o.modifiers.new("sub", "SUBSURF"); md.levels = nivel; md.render_levels = nivel; return o

def caja(nombre, tam, pos, m, bisel=0.02, padre=None):
    bpy.ops.mesh.primitive_cube_add(size=1, location=pos); o = act(); o.name = nombre; o.scale = tam
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bisel: bv = o.modifiers.new("bisel", "BEVEL"); bv.width = bisel; bv.segments = 4
    bpy.ops.object.shade_smooth(); o.parent = padre; return asignar(o, m)

def esfera(nombre, r, pos, m, esc=(1, 1, 1), padre=None):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=pos, segments=48, ring_count=24); o = act(); o.name = nombre
    o.scale = esc; bpy.ops.object.shade_smooth(); o.parent = padre; return asignar(o, m)

def tubo(nombre, puntos, grosor, m, padre=None):
    cu = bpy.data.curves.new(nombre, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = grosor; cu.bevel_resolution = 6
    cu.use_fill_caps = True
    sp = cu.splines.new("BEZIER"); sp.bezier_points.add(len(puntos) - 1)
    for bp, p in zip(sp.bezier_points, puntos):
        bp.co = p; bp.handle_left_type = bp.handle_right_type = "AUTO"
    o = bpy.data.objects.new(nombre, cu); sc.collection.objects.link(o); o.parent = padre
    cu.materials.append(m); return o

def importar(aid, pos, rot_z=0.0, esc=1.0):
    carpeta = os.path.join(PH, "model", aid)
    g = [f for f in os.listdir(carpeta) if f.endswith(".gltf")] if os.path.isdir(carpeta) else []
    if not g: return None
    antes = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=os.path.join(carpeta, g[0]))
    raiz = bpy.data.objects.new(aid, None); sc.collection.objects.link(raiz)
    for o in [o for o in bpy.data.objects if o not in antes and o is not raiz]:
        if o.parent is None: o.parent = raiz
    raiz.location = pos; raiz.rotation_euler = (0, 0, rot_z); raiz.scale = (esc, esc, esc); return raiz

def ver(o, si):
    o.hide_render = not si
    for h in o.children_recursive: h.hide_render = not si

# ---------- cocina ----------
M = {
    "pared": mat_tex("azulejo", "long_white_tiles", 1.6, (1.0, 0.95, 0.88)), "piso": mat_tex("piso", "laminate_floor_02", 0.6),
    "cubierta": mat_tex("marmol", "marble_01", 0.8), "gabinete": mat("gabinete", (0.018, 0.035, 0.09), 0.4, coat=0.15),
    "jaladera": mat("jaladera", (0.8, 0.8, 0.82), 0.2, 1.0), "piel": mat("piel", (0.86, 0.6, 0.44), 0.45, sss=0.15),
    "negro": mat("ojo", (0.005, 0.005, 0.005), 0.05), "blanco": mat("brillo", (1, 1, 1), 0.2, emis=((1, 1, 1), 3)),
    "boca": mat("boca", (0.35, 0.02, 0.04), 0.4), "labio": mat("labio", (0.75, 0.12, 0.15), 0.35),
    "rubor": mat("rubor", (0.95, 0.4, 0.4), 0.6), "lagrima": mat("lagrima", (0.35, 0.65, 1.0), 0.05, emis=((0.3, 0.6, 1.0), 0.8)),
    "pelo_ella": mat("pelo_ella", (0.16, 0.07, 0.035), 0.4, coat=0.5), "pelo_el": mat("pelo_el", (0.05, 0.035, 0.025), 0.5),
    "sueter": mat("sueter", (0.16, 0.26, 0.09), 0.85), "camisa": mat("camisa", (0.06, 0.13, 0.32), 0.7),
    "pantalon": mat("pantalon", (0.04, 0.04, 0.06), 0.8), "tel": mat("tel", (0.03, 0.03, 0.035), 0.15, coat=1.0),
    "pantalla": mat("pantalla", (0.3, 0.5, 1), 0.2, emis=((0.45, 0.65, 1.0), 4)),
}
caja("piso", (9, 9, 0.1), (0, 0, -0.05), M["piso"], 0)
caja("pared", (9, 0.1, 4), (0, 1.6, 2), M["pared"], 0)
caja("pared_izq", (0.1, 9, 4), (-3.2, 0, 2), M["pared"], 0)
caja("gabinete_bajo", (4.2, 0.62, 0.9), (0.3, 1.25, 0.45), M["gabinete"], 0.015)
caja("cubierta", (4.3, 0.7, 0.05), (0.3, 1.22, 0.925), M["cubierta"], 0.01)
caja("gabinete_alto", (4.2, 0.36, 0.8), (0.3, 1.38, 2.35), M["gabinete"], 0.015)
for i in range(5):
    x = -1.5 + i * 0.9
    caja(f"jal_b{i}", (0.22, 0.03, 0.025), (x, 0.92, 0.78), M["jaladera"], 0.008)
    caja(f"jal_a{i}", (0.025, 0.03, 0.22), (x + 0.3, 1.18, 2.1), M["jaladera"], 0.008)
bpy.ops.mesh.primitive_cylinder_add(radius=0.006, depth=1.2, location=(-0.4, 0.4, 3.4)); asignar(act(), M["negro"])
bpy.ops.mesh.primitive_cone_add(radius1=0.24, radius2=0.06, depth=0.24, location=(-0.4, 0.4, 2.78)); asignar(act(), mat("lampara", (0.05, 0.35, 0.27), 0.35, coat=0.5))
bpy.ops.object.light_add(type="POINT", location=(-0.4, 0.4, 2.6)); L = act(); L.data.energy = 90; L.data.color = (1, 0.82, 0.6); L.data.shadow_soft_size = 0.15
importar("wooden_cutting_board", (1.7, 1.28, 0.95), 0.3)
importar("pot_enamel_01", (2.1, 1.3, 0.95))
importar("potted_plant_01", (-1.6, 1.3, 0.95), 0, 0.8)
importar("wooden_bowl_01", (1.25, 1.15, 0.95))

# ---------- freidora (diseño de la ficha: negra, panel táctil arriba, franja plateada, cajón con ventana y asa) ----------
FX, FY, FZ = 0.55, 1.18, 0.95
FR = bpy.data.objects.new("freidora", None); sc.collection.objects.link(FR); FR.location = (FX, FY, FZ)
cuerpo_m = mat("freidora", (0.012, 0.012, 0.014), 0.32, coat=0.6)
vidrio_m = mat("vidrio_panel", (0.0, 0.0, 0.0), 0.04, coat=1.0)
plata_m = mat("plata", (0.75, 0.75, 0.77), 0.18, 1.0)
W, D, H = 0.293, 0.362, 0.296
caja("f_cuerpo", (W, D, H), (0, 0, H / 2), cuerpo_m, 0.035, FR)
caja("f_panel", (W - 0.02, 0.008, 0.085), (0, -D / 2 - 0.001, 0.245), vidrio_m, 0.006, FR)
caja("f_franja", (W - 0.004, 0.01, 0.026), (0, -D / 2 - 0.002, 0.188), plata_m, 0.004, FR)
iconos_m = mat("iconos", (1, 1, 1), 0.3, emis=((0.85, 0.9, 1.0), 2.5))
for i in range(10):
    caja(f"f_icono{i}", (0.009, 0.002, 0.009), (-0.11 + i * 0.0245, -D / 2 - 0.006, 0.272), iconos_m, 0.002, FR)
bpy.ops.object.text_add(location=(0, -D / 2 - 0.0065, 0.232)); DISP = act(); DISP.name = "f_display"
DISP.data.align_x = "CENTER"; DISP.data.size = 0.03; DISP.rotation_euler = (math.radians(90), 0, 0); DISP.parent = FR
asignar(DISP, mat("display", (1, 1, 1), 0.3, emis=((0.92, 0.95, 1.0), 6)))
CAJON = bpy.data.objects.new("f_cajon", None); sc.collection.objects.link(CAJON); CAJON.parent = FR
caja("f_frente", (W - 0.012, 0.02, 0.165), (0, -D / 2 - 0.006, 0.088), cuerpo_m, 0.012, CAJON)
VENT_ON = mat("ventana_on", (0.1, 0.035, 0.005), 0.15, emis=((1.0, 0.38, 0.05), 1.1), coat=1.0)
VENT_OFF = mat("ventana_off", (0.03, 0.025, 0.02), 0.08, coat=1.0)
VENT = caja("f_ventana", (0.2, 0.004, 0.095), (0, -D / 2 - 0.017, 0.093), VENT_ON, 0.006, CAJON)
caja("f_asa", (0.036, 0.035, 0.13), (0, -D / 2 - 0.033, 0.09), mat("asa", (0.02, 0.02, 0.022), 0.4), 0.012, CAJON)
caja("f_asa_filo", (0.044, 0.03, 0.136), (0, -D / 2 - 0.026, 0.09), plata_m, 0.012, CAJON)
caja("f_canasta", (W - 0.04, D - 0.06, 0.13), (0, 0.0, 0.085), mat_brillos("canasta"), 0.01, CAJON)
CONT = {
    "papas": [caja(f"papa{i}", (0.012, 0.012, 0.07), (-0.08 + (i % 7) * 0.026, -0.06 + (i // 7) * 0.04, 0.16), mat("papa", (0.95, 0.68, 0.22), 0.6), 0.003, CAJON) for i in range(21)],
    "pollo": [esfera("pollo", 0.1, (0, -0.01, 0.17), mat("pollo", (0.45, 0.2, 0.05), 0.35, coat=0.7), (1.2, 1.0, 0.8), CAJON)],
    "tel": [caja("tel_canasta", (0.08, 0.16, 0.012), (0, -0.01, 0.158), M["tel"], 0.008, CAJON)],
}
for o in FR.children_recursive:
    if o.type in ("MESH", "FONT"): o.rotation_euler.z += 0  # (orientación ya frontal a -Y)

# isla de cocina (solo en las tomas que la piden con "isla": true)
ISLA = bpy.data.objects.new("isla", None); sc.collection.objects.link(ISLA)
caja("isla_base", (1.1, 0.62, 0.9), (0, 0, 0.45), M["gabinete"], 0.015, ISLA)
caja("isla_tapa", (1.2, 0.7, 0.05), (0, 0, 0.925), M["cubierta"], 0.01, ISLA)
ISLA.location = (0.3, -0.3, 0)

# ---------- personajes juguete (originales) ----------
HZ = 1.62
EXPR = {  # boca: tipo, cejas: (giro interno en grados, alto)
    "sonrisa": ("arco", -0.035, 0, 0.0), "habla": ("abierta", 0, 0, 0.0), "o": ("o", 0, -8, 0.03),
    "triste": ("arco", 0.03, 18, 0.0), "enojo": ("plana", 0, -20, -0.02), "picara": ("arco", -0.025, -12, 0.0),
    "grito": ("grande", 0, 22, 0.04),
}

class Personaje:
    def __init__(s, nombre, pos, rot_z, pelo, ropa, mujer):
        s.n = nombre; s.mujer = mujer; s.ropa = ropa; s.pelo = pelo
        s.g = bpy.data.objects.new(nombre, None); sc.collection.objects.link(s.g); s.g.location = pos; s.g.rotation_euler = (0, 0, rot_z)
        g = s.g
        s.torso = esfera(nombre + "_torso", 0.3, (0, 0, 1.06), M[ropa], (0.95, 0.8, 1.2), g)
        s.brillos = []
        suave(caja(nombre + "_piernas", (0.42, 0.3, 0.8), (0, 0, 0.42), M["pantalon"], 0.1, g), 1)
        s.cab = bpy.data.objects.new(nombre + "_cab", None); sc.collection.objects.link(s.cab); s.cab.parent = g; s.cab.location = (0, 0, HZ)
        c = s.cab
        esfera(nombre + "_cabeza", 0.34, (0, 0, 0), M["piel"], (1, 0.95, 1.0), c)
        esfera(nombre + "_nariz", 0.045, (0, -0.335, -0.03), M["piel"], padre=c)
        s.ojos, s.cejas, s.lagr, s.extra = [], [], [], []
        for lado in (-1, 1):
            s.ojos.append(esfera(f"{nombre}_ojo{lado}", 0.062, (0.12 * lado, -0.29, 0.05), M["negro"], (1, 0.6, 1.2), c))
            s.brillos.append(esfera(f"{nombre}_brillo{lado}", 0.018, (0.12 * lado + 0.02, -0.335, 0.085), M["blanco"], padre=c))
            esfera(f"{nombre}_rubor{lado}", 0.05, (0.2 * lado, -0.265, -0.07), M["rubor"], (1, 0.3, 0.6), c)
            s.cejas.append(caja(f"{nombre}_ceja{lado}", (0.095, 0.02, 0.02), (0.12 * lado, -0.3, 0.165), M[pelo], 0.008, c))
            s.lagr.append(esfera(f"{nombre}_lagrima{lado}", 0.03, (0.14 * lado, -0.3, -0.06), M["lagrima"], (0.8, 0.5, 1.6), c))
        s.bocas = {
            "arco": tubo(nombre + "_boca_arco", [(-0.075, -0.322, -0.12), (0, -0.33, -0.155), (0.075, -0.322, -0.12)], 0.012, M["boca"], c),
            "arco_inv": tubo(nombre + "_boca_inv", [(-0.07, -0.322, -0.15), (0, -0.33, -0.115), (0.07, -0.322, -0.15)], 0.012, M["boca"], c),
            "plana": tubo(nombre + "_boca_plana", [(-0.06, -0.325, -0.135), (0, -0.33, -0.137), (0.06, -0.325, -0.135)], 0.011, M["boca"], c),
            "abierta": esfera(nombre + "_boca_ab", 0.055, (0, -0.31, -0.135), M["boca"], (1.2, 0.35, 0.7), c),
            "o": esfera(nombre + "_boca_o", 0.04, (0, -0.315, -0.135), M["boca"], (0.8, 0.35, 0.9), c),
            "grande": esfera(nombre + "_boca_gr", 0.075, (0, -0.3, -0.14), M["boca"], (1.2, 0.4, 1.1), c),
        }
        esfera(nombre + "_pelo", 0.365, (0, 0.07, 0.13), M[pelo], (1.03, 1.0, 0.82) if mujer else (1.03, 1.0, 0.72), c)
        if mujer:
            suave(caja(nombre + "_melena", (0.76, 0.3, 0.85), (0, 0.16, -0.3), M[pelo], 0.14, c), 2)
            for lado in (-1, 1):
                suave(caja(f"{nombre}_mecha{lado}", (0.12, 0.2, 0.7), (0.3 * lado, -0.12, -0.22), M[pelo], 0.05, c), 2)
            esfera(nombre + "_fleco", 0.26, (0.1, -0.2, 0.27), M[pelo], (1.25, 0.55, 0.4), c)
        else:
            esfera(nombre + "_copete", 0.2, (0.05, -0.18, 0.3), M[pelo], (1.4, 0.6, 0.45), c)
            s.extra.append(esfera(nombre + "_sudor", 0.035, (0.3, -0.18, 0.12), M["lagrima"], (0.7, 0.5, 1.4), c))
        s.manos = [esfera(f"{nombre}_mano{lado}", 0.07, (0.3 * lado, -0.12, 0.92), M["piel"], padre=g) for lado in (-1, 1)]
        s.brazos = []
        s.tel = caja(nombre + "_tel", (0.09, 0.012, 0.17), (0, 0, 0), M["tel"], 0.01)
        caja(nombre + "_telp", (0.08, 0.002, 0.155), (0, -0.007, 0), M["pantalla"], 0.0, s.tel)

    def pose(s, d):
        ver(s.g, d.get("ver", True))
        if not d.get("ver", True): return
        if not hasattr(s, "base"): s.base = (tuple(s.g.location), s.g.rotation_euler.z)
        s.g.location = Vector(d.get("pos", s.base[0])) + Vector((0, 0, d.get("dz", 0.0)))
        s.g.rotation_euler.z = (math.radians(d["rot"]) if "rot" in d else s.base[1]) + math.radians(d.get("drot", 0.0))
        s.torso.scale = (0.95 * (2 - d.get("resp", 1.0)) ** 0.5, 0.8, 1.2 * d.get("resp", 1.0))
        for o in s.ojos: o.scale.z = 1.2 * (0.1 if d.get("parp") else 1.0)
        for o in s.brillos: o.hide_render = bool(d.get("parp"))
        bpy.context.view_layer.update()
        tipo, alto, giro, sube = EXPR[d.get("expr", "sonrisa")]
        for k, o in s.bocas.items(): o.hide_render = True
        clave = "arco_inv" if (tipo == "arco" and alto > 0) else tipo
        s.bocas[clave].hide_render = False
        for lado, cj in zip((-1, 1), s.cejas):
            cj.rotation_euler = (0, math.radians(giro * lado), 0); cj.location.z = 0.165 + sube
        llora = d.get("expr") == "triste"
        for t in s.lagr: t.hide_render = not llora
        for e in s.extra: e.hide_render = not d.get("sudor", False)
        # mirada: giro de cabeza hacia un punto
        s.cab.rotation_euler = (0, 0, 0)
        if d.get("mira"):
            loc = s.g.matrix_world.inverted() @ Vector(d["mira"]); dz = loc - Vector((0, 0, HZ))
            s.cab.rotation_euler = (max(-0.35, min(0.35, math.atan2(dz.z, -dz.y) * 0.6)), 0, max(-0.6, min(0.6, math.atan2(dz.x, -dz.y) * 0.7)))
        cd = d.get("cab_d", (0, 0, 0)); s.cab.rotation_euler = tuple(x + y for x, y in zip(s.cab.rotation_euler, cd))
        # brazos como tubos hombro→mano (mano derecha opcional en un punto del mundo)
        for b in s.brazos: bpy.data.objects.remove(b, do_unlink=True)
        s.brazos = []
        for i, lado in enumerate((-1, 1)):
            mano = Vector((0.31 * lado, -0.12, 0.9))
            if lado == 1 and d.get("mano_d"): mano = s.g.matrix_world.inverted() @ Vector(d["mano_d"])
            s.manos[i].location = mano
            hombro = Vector((0.24 * lado, -0.02, 1.3)); codo = (hombro + mano) / 2 + Vector((0.08 * lado, 0.04, -0.05))
            s.brazos.append(tubo(f"{s.n}_brazo{lado}", [hombro, codo, mano], 0.07, M[s.ropa], s.g))
        s.tel.hide_render = not d.get("tel", False)
        for h in s.tel.children: h.hide_render = s.tel.hide_render
        if d.get("tel"):
            s.tel.parent = s.g; s.tel.location = s.manos[1].location + Vector((0.0, -0.06, 0.08))
            s.tel.rotation_euler = (math.radians(-15), 0, 0)

ELLA = Personaje("ella", (-0.75, -0.25, 0), math.radians(28), "pelo_ella", "sueter", True)
EL = Personaje("el", (0.15, -0.6, 0), math.radians(-25), "pelo_el", "camisa", False)
bpy.context.view_layer.update()

# ---------- luz y mundo ----------
hdr = os.path.join(PH, "hdri", "brown_photostudio_02")
w = bpy.data.worlds.new("mundo"); sc.world = w; w.use_nodes = True
if os.path.isdir(hdr):
    env = w.node_tree.nodes.new("ShaderNodeTexEnvironment"); env.image = bpy.data.images.load(os.path.join(hdr, os.listdir(hdr)[0]))
    w.node_tree.links.new(env.outputs["Color"], w.node_tree.nodes["Background"].inputs["Color"])
    w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.3
bpy.ops.object.light_add(type="AREA", location=(-1.5, -3.0, 3.0)); k = act(); k.data.energy = 650; k.data.size = 2.5
k.rotation_euler = (math.radians(55), 0, math.radians(-25))
bpy.ops.object.light_add(type="AREA", location=(2.5, -1.5, 2.2)); r = act(); r.data.energy = 260; r.data.size = 1.5; r.data.color = (0.8, 0.9, 1)
r.rotation_euler = (math.radians(60), 0, math.radians(50))
bpy.ops.object.camera_add(location=(0, -4, 1.6)); cam = act(); sc.camera = cam

# ---------- render de cada pose ----------
def colocar(p):
    ELLA.pose(p.get("ella", {})); EL.pose(p.get("el", {}))
    f = p.get("fr", {})
    ver(ISLA, p.get("isla", False)); ver(FR, f.get("ver", True))
    sc.render.film_transparent = bool(p.get("transparente", False))
    FR.location = f.get("pos", (FX, FY, FZ)); FR.rotation_euler.z = math.radians(f.get("rot", 0))
    DISP.data.body = f"{int(round(f['temp']))}°C  05" if "temp" in f else f.get("display", "200°C  05")
    CAJON.location = (0, -0.2 * f.get("abierta", 0.0), 0)
    VENT.data.materials[0] = VENT_ON if f.get("luz", True) else VENT_OFF
    for k, objs in CONT.items():
        for o in objs: o.hide_render = (k != f.get("contenido", "vacio")) or f.get("abierta", 0) < 0.3
    pos, mira, lente = p["cam"]
    cam.location = pos; cam.data.lens = lente
    dv = Vector(mira) - Vector(pos); cam.rotation_euler = dv.to_track_quat("-Z", "Y").to_euler()
    cam.data.dof.use_dof = bool(p.get("f")); cam.data.dof.focus_distance = dv.length; cam.data.dof.aperture_fstop = p.get("f") or 8
    bpy.context.view_layer.update()

def render(p, ruta):
    colocar(p); sc.render.filepath = ruta; bpy.ops.render.render(write_still=True)

def ancla(punto):
    """[u, v, s]: posición en pantalla (0..1, origen arriba-izq.) del punto y ancho en pantalla de 1 m a esa distancia."""
    from bpy_extras.object_utils import world_to_camera_view
    P = Vector(punto); der = cam.matrix_world.to_quaternion() @ Vector((1, 0, 0))
    a0 = world_to_camera_view(sc, cam, P); a1 = world_to_camera_view(sc, cam, P + der)
    return [round(a0.x, 4), round(1 - a0.y, 4), round(a1.x - a0.x, 4)]

os.makedirs(a.outdir, exist_ok=True)
solo = set(filter(None, a.solo.split(",")))
PLANO = json.load(open(a.plano))
if not a.anim:
    for p in PLANO:
        if solo and p["id"] not in solo: continue
        render(p, os.path.join(a.outdir, p["id"] + ".png"))
        print("LISTO", p["id"], flush=True)
else:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from pk_anim import cuadros
    for carpeta, n, gen in cuadros(PLANO, json.load(open(a.anim)), json.load(open(a.voz)), a.fps):
        if solo and carpeta.split("_", 1)[1] not in solo: continue
        os.makedirs(os.path.join(a.outdir, carpeta), exist_ok=True)
        anclas = []
        for i in range(n):
            ruta = os.path.join(a.outdir, carpeta, f"{i:04d}.png"); p = gen(i)
            if os.path.exists(ruta):  # reanudable
                if p.get("ancla"): colocar(p)
            else: render(p, ruta)
            if p.get("ancla"): anclas.append(ancla(p["ancla"]))
        if anclas: json.dump(anclas, open(os.path.join(a.outdir, carpeta + ".ancla.json"), "w"))
        print("LISTO", carpeta, n, flush=True)
