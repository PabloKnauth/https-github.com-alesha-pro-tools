"""Joyería Paco .925 — v3 (dic 2026): escenarios editoriales (referencias de cine/documental del cliente).

Escenas:
  muro     pared de yeso con la sombra de una ventana (sol cálido) y la pieza flotando delante, girando despacio.
           Además del fotograma, guarda una MÁSCARA de la pieza (mask/NNNN.png) para poner texto gigante DETRÁS de ella.
  galeria  pasillo de museo: lambrín de madera oscura, lámpara de cuadro y una vitrina con marco dorado que contiene
           la pieza (o el logo: --cuadro logo). La cámara avanza hacia la vitrina.

  python3 -I paco_blender3.py --escena muro --pieza cadena --frames 0 59 --n 60 --out DIR
        [--tono oscuro|claro] [--oxido 0] [--oxido-fin 1] [--giro 120] [--empuje 0.6] [--res 720] [--samples 24]
        [--cuadro pieza|logo|vacio] [--logo ruta.jpg] [--mascara]
Piezas: cadena | anillo | duo | ninguna
"""
import argparse, math, os, sys
import bpy
from mathutils import Vector, Euler

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paco_piezas as PZ  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--escena", default="muro")
ap.add_argument("--pieza", default="cadena")
ap.add_argument("--tono", default="oscuro")
ap.add_argument("--frames", nargs=2, type=int, default=[0, 0])
ap.add_argument("--n", type=int, default=60)
ap.add_argument("--out", required=True)
ap.add_argument("--res", type=int, default=720)
ap.add_argument("--samples", type=int, default=24)
ap.add_argument("--oxido", type=float, default=0.0)
ap.add_argument("--oxido-fin", type=float, default=None)
ap.add_argument("--giro", type=float, default=110.0, help="grados que gira la pieza durante la toma")
ap.add_argument("--empuje", type=float, default=0.6, help="cuánto se acerca la cámara (unidades)")
ap.add_argument("--cuadro", default="pieza")
ap.add_argument("--logo", default="")
ap.add_argument("--proyeccion", default="", help="galería: guardar JSON con el rectángulo del cuadro (px 1080x1920) por fotograma")
ap.add_argument("--solo-proyeccion", action="store_true")
ap.add_argument("--figaro", action="store_true", help="cadena = Cadena Figaro Diamantada 7mm del catálogo")
ap.add_argument("--mascara", action="store_true", help="guardar máscara de la pieza (solo muro)")
a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.device = "CPU"
sc.cycles.samples = a.samples
sc.cycles.use_adaptive_sampling = True
sc.cycles.adaptive_threshold = 0.02
sc.cycles.use_denoising = True
sc.render.use_persistent_data = True
sc.cycles.max_bounces = 6
sc.cycles.glossy_bounces = 4
sc.cycles.diffuse_bounces = 3
sc.cycles.caustics_reflective = False
sc.cycles.caustics_refractive = False
sc.render.resolution_x = a.res
sc.render.resolution_y = int(a.res * 16 / 9)
sc.render.image_settings.file_format = "JPEG"
sc.render.image_settings.quality = 93
sc.view_settings.view_transform = "AgX"
sc.view_settings.look = "AgX - Medium High Contrast"
sc.render.fps = 30

PZ.FIGARO = a.figaro
PZ.init(a.oxido)
PLATA = PZ.PLATA


def ease(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


def mat(name, color, rough=0.6, metal=0.0, spec=0.5):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1); b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal; b.inputs["Specular IOR Level"].default_value = spec
    return m


def caja(name, loc, size, m, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = bpy.context.object; o.name = name; o.scale = size
    o.data.materials.append(m)
    return o


def invisible(o):
    """bloquea luz (proyecta sombra) pero la cámara y los reflejos no lo ven."""
    o.visible_camera = False; o.visible_glossy = False; o.visible_diffuse = False


def area(name, loc, size, power, color=(1, 1, 1), look=(0, 0, 1), sy=None):
    ld = bpy.data.lights.new(name, "AREA"); ld.energy = power; ld.color = color
    ld.shape = "RECTANGLE"; ld.size = size; ld.size_y = sy if sy else size
    o = bpy.data.objects.new(name, ld); bpy.context.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return o


def mat_yeso(color):
    """yeso / estuco con relieve suave."""
    m = bpy.data.materials.new("yeso"); m.use_nodes = True
    N = m.node_tree.nodes; L = m.node_tree.links; b = N["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.92; b.inputs["Specular IOR Level"].default_value = 0.2
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 3.0; nz.inputs["Detail"].default_value = 10.0
    cr = N.new("ShaderNodeValToRGB"); e = cr.color_ramp.elements
    e[0].color = (color[0] * 0.82, color[1] * 0.82, color[2] * 0.82, 1); e[1].color = (color[0] * 1.12, color[1] * 1.1, color[2] * 1.08, 1)
    L.new(nz.outputs["Fac"], cr.inputs[0]); L.new(cr.outputs[0], b.inputs["Base Color"])
    nz2 = N.new("ShaderNodeTexNoise"); nz2.inputs["Scale"].default_value = 60.0; nz2.inputs["Detail"].default_value = 6.0
    bump = N.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.25; bump.inputs["Distance"].default_value = 0.02
    L.new(nz2.outputs["Fac"], bump.inputs["Height"]); L.new(bump.outputs["Normal"], b.inputs["Normal"])
    return m


def mat_madera(color):
    m = bpy.data.materials.new("madera"); m.use_nodes = True
    N = m.node_tree.nodes; L = m.node_tree.links; b = N["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.42; b.inputs["Specular IOR Level"].default_value = 0.35
    tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1.0, 1.0, 14.0)
    wv = N.new("ShaderNodeTexWave"); wv.wave_type = "BANDS"; wv.inputs["Scale"].default_value = 2.2
    wv.inputs["Distortion"].default_value = 6.0; wv.inputs["Detail"].default_value = 4.0
    L.new(tc.outputs["Object"], mp.inputs["Vector"]); L.new(mp.outputs[0], wv.inputs["Vector"])
    cr = N.new("ShaderNodeValToRGB"); e = cr.color_ramp.elements
    e[0].color = (color[0] * 0.6, color[1] * 0.6, color[2] * 0.6, 1); e[1].color = (*color, 1)
    L.new(wv.outputs["Fac"], cr.inputs[0]); L.new(cr.outputs[0], b.inputs["Base Color"])
    return m


# ---------------- pieza ----------------
root = bpy.data.objects.new("pieza", None); bpy.context.collection.objects.link(root)
piezas = []


def hacer_pieza(parent, cual, s=1.0):
    if cual == "cadena":
        c = bpy.data.objects.new("cad", None); bpy.context.collection.objects.link(c); c.parent = parent
        PZ.cadena(c); c.scale = (s, s, s)
    elif cual == "anillo":
        r = bpy.data.objects.new("rg", None); bpy.context.collection.objects.link(r); r.parent = parent
        PZ.anillo(r, scale=s)
    elif cual == "duo":
        hacer_pieza(parent, "cadena", s * 0.8)
        r = bpy.data.objects.new("rg2", None); bpy.context.collection.objects.link(r); r.parent = parent
        PZ.anillo(r, scale=0.42 * s); r.location = (0, -0.9 * s, -0.1 * s)


GOLD_M = mat("oro", (0.83, 0.6, 0.25), rough=0.22, metal=1.0)
cam_d = bpy.data.cameras.new("cam"); cam = bpy.data.objects.new("cam", cam_d)
bpy.context.collection.objects.link(cam); sc.camera = cam
cam_d.dof.use_dof = True; cam_d.dof.aperture_blades = 7
ocultables = []  # fondo que se vuelve "holdout" en la pasada de máscara

if a.escena == "muro":
    clara = a.tono == "claro"
    pared_col = (0.62, 0.58, 0.52) if clara else (0.13, 0.115, 0.1)
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 1.6, 2.0), rotation=(math.radians(90), 0, 0))
    pared = bpy.context.object; pared.scale = (14, 10, 1); pared.data.materials.append(mat_yeso(pared_col))
    bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, -1.4))
    piso = bpy.context.object; piso.data.materials.append(mat("piso", (0.05, 0.045, 0.04) if not clara else (0.4, 0.37, 0.33), rough=0.7))
    ocultables += [pared, piso]
    # sol cálido a través de una ventana (marco + cruz + persiana) → sombras sobre la pared
    sun_d = bpy.data.lights.new("sol", "SUN"); sun_d.energy = 6.5 if not clara else 4.5
    sun_d.color = (1.0, 0.78, 0.52); sun_d.angle = math.radians(2.2)
    sun = bpy.data.objects.new("sol", sun_d); bpy.context.collection.objects.link(sun)
    sun_dir = Vector((-0.55, 0.75, -0.38)).normalized()       # viene de arriba-izquierda-frente
    sun.rotation_euler = (-sun_dir).to_track_quat("Z", "Y").to_euler()
    wc = Vector((0, 1.6, 2.0)) - sun_dir * 5.0                # centro de la ventana sobre el rayo
    ventana = bpy.data.objects.new("ventana", None); bpy.context.collection.objects.link(ventana)
    ventana.location = wc; ventana.rotation_euler = (-sun_dir).to_track_quat("Z", "Y").to_euler()
    negro = mat("bloqueo", (0, 0, 0), rough=1)
    W, H, t = 3.4, 4.6, 0.16
    partes = [((0, 0, 0), (W + 4, 4, 0.05), (0, H / 2 + 2, 0))]  # pared alrededor (arriba)
    partes += [((0, 0, 0), (W + 4, 4, 0.05), (0, -H / 2 - 2, 0)), ((0, 0, 0), (4, H, 0.05), (W / 2 + 2, 0, 0)),
               ((0, 0, 0), (4, H, 0.05), (-W / 2 - 2, 0, 0)), ((0, 0, 0), (t, H, 0.05), (0, 0, 0)), ((0, 0, 0), (W, t, 0.05), (0, 0.4, 0))]
    for k in range(7):  # persiana horizontal en la mitad inferior
        partes.append(((0, 0, 0), (W, 0.07, 0.05), (0, -0.4 - k * 0.27, 0)))
    for _, size, loc in partes:
        o = caja("v", loc, size, negro); o.parent = ventana; invisible(o)
    # relleno suave para que la sombra no sea negra; contorno dorado en la pieza
    area("relleno", (3.5, -6, 2.5), 6, 260 if not clara else 420, color=(0.85, 0.9, 1.0), look=(0, 0, 1))
    area("contorno", (-3.5, 1.2, 3.0), 2.5, 380, color=(1.0, 0.75, 0.4), look=(0, 0, 1))
    area("tira", (2.0, -4.5, 4.0), 5.0, 420, sy=0.3, look=(0, 0, 1))
    w = bpy.data.worlds.new("mundo"); w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.02, 0.018, 0.016, 1) if not clara else (0.12, 0.11, 0.1, 1)
    sc.world = w
    # pieza flotando delante de la pared
    hacer_pieza(root, a.pieza if a.pieza != "ninguna" else "", 1.0)
    root.location = (0, 0, 1.75)
    if a.pieza == "cadena":
        base = Euler((math.radians(62), 0, 0))
        root.scale = (0.66, 0.66, 0.66)
    elif a.pieza == "anillo":
        base = Euler((math.radians(8), 0, 0)); root.scale = (0.8, 0.8, 0.8)
    else:
        base = Euler((math.radians(55), 0, 0)); root.scale = (0.66, 0.66, 0.66)
    FOCUS = Vector((0, 0, 1.75)); cam_d.lens = 50

    def pose(f):
        u = ease(f / max(1, a.n - 1))
        d = 9.0 - a.empuje * u
        pos = FOCUS + Vector((0.25 - 0.5 * u, -d, 0.2))
        return pos, FOCUS, 2.8

    def animar(f):
        u = f / max(1, a.n - 1)
        r = base.copy(); r.rotate(Euler((0, 0, math.radians(-a.giro / 2 + a.giro * ease(u)))))
        e = base.to_matrix() @ Euler((0, 0, math.radians(-a.giro / 2 + a.giro * ease(u)))).to_matrix()
        root.rotation_euler = e.to_euler()
        root.location = (0, 0, 1.75 + 0.05 * math.sin(u * math.pi * 2))

elif a.escena == "galeria":
    nogal = mat_madera((0.16, 0.085, 0.045))
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 3.0, 3.0), rotation=(math.radians(90), 0, 0))
    pared = bpy.context.object; pared.scale = (5, 6, 1); pared.data.materials.append(nogal)
    mold = mat("moldura", (0.11, 0.06, 0.03), rough=0.5)
    for (x, z, ww, hh) in [(0, 1.0, 3.6, 1.6), (0, 4.4, 3.6, 2.6)]:  # paneles con moldura
        for (lx, lz, sx, sz) in [(x, z + hh / 2, ww, 0.06), (x, z - hh / 2, ww, 0.06), (x - ww / 2, z, 0.06, hh), (x + ww / 2, z, 0.06, hh)]:
            caja("m", (lx, 2.97, lz), (sx, 0.05, sz), mold)
    caja("zoclo", (0, 2.9, 0.12), (6, 0.2, 0.24), mold)
    for sx_ in (-1, 1):  # paredes laterales del pasillo
        bpy.ops.mesh.primitive_plane_add(size=1, location=(sx_ * 2.6, -2, 3.0), rotation=(math.radians(90), 0, math.radians(90)))
        pl = bpy.context.object; pl.scale = (12, 6, 1); pl.data.materials.append(nogal)
    bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, 0))
    bpy.context.object.data.materials.append(mat_madera((0.09, 0.05, 0.03)))
    # vitrina con marco dorado
    cz = 3.0
    fw, fh = 1.7, 2.1
    for (lx, lz, sx, sz) in [(0, cz + fh / 2, fw + 0.24, 0.12), (0, cz - fh / 2, fw + 0.24, 0.12), (-fw / 2, cz, 0.12, fh), (fw / 2, cz, 0.12, fh)]:
        caja("marco", (lx, 2.82, lz), (sx, 0.22, sz), GOLD_M)
    terciopelo = mat("terciopelo", (0.012, 0.011, 0.012), rough=1.0, spec=0.1)
    caja("fondo_vitrina", (0, 2.93, cz), (fw, 0.04, fh), terciopelo)
    if a.cuadro == "logo" and a.logo:
        img = bpy.data.images.load(a.logo)
        ml = bpy.data.materials.new("logo"); ml.use_nodes = True
        N = ml.node_tree.nodes; b = N["Principled BSDF"]; tx = N.new("ShaderNodeTexImage"); tx.image = img
        ml.node_tree.links.new(tx.outputs["Color"], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.55
        if img.channels == 4:  # logo vectorizado con transparencia: se ve el terciopelo detrás
            ml.node_tree.links.new(tx.outputs["Alpha"], b.inputs["Alpha"])
            if hasattr(ml, "blend_method"): ml.blend_method = "BLEND"
            # que el foco no lo queme: poca reflectancia + emisión suave con sus colores reales
            mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs["Factor"].default_value = 1.0
            ml.node_tree.links.new(tx.outputs["Color"], mx.inputs["A"]); mx.inputs["B"].default_value = (0.3, 0.3, 0.3, 1)
            ml.node_tree.links.new(mx.outputs["Result"], b.inputs["Base Color"])
            ml.node_tree.links.new(tx.outputs["Color"], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = 0.55
            b.inputs["Specular IOR Level"].default_value = 0.15; b.inputs["Roughness"].default_value = 0.8
        bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 2.9, cz), rotation=(math.radians(90), 0, 0))
        lg = bpy.context.object; lg.scale = (fw * 0.86, fw * 0.86, 1); lg.data.materials.append(ml)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    elif a.cuadro == "pieza" and a.pieza != "ninguna":
        hacer_pieza(root, a.pieza, 0.4 if a.pieza != "anillo" else 0.62)
        root.location = (0, 2.7, cz); root.rotation_euler = (math.radians(90 if a.pieza != "anillo" else 6), 0, 0)
    # lámpara de cuadro (barra de latón) + foco
    caja("lampara", (0, 2.55, cz + fh / 2 + 0.38), (1.1, 0.12, 0.08), GOLD_M)
    caja("brazo", (0, 2.75, cz + fh / 2 + 0.3), (0.04, 0.4, 0.04), GOLD_M)
    sp_d = bpy.data.lights.new("foco", "SPOT"); sp_d.energy = 900; sp_d.color = (1.0, 0.8, 0.55)
    sp_d.spot_size = math.radians(95); sp_d.spot_blend = 0.55; sp_d.shadow_soft_size = 0.25
    spo = bpy.data.objects.new("foco", sp_d); bpy.context.collection.objects.link(spo)
    spo.location = (0, 2.35, cz + fh / 2 + 0.32); spo.rotation_euler = (Vector((0, 2.9, cz - 0.6)) - spo.location).to_track_quat("-Z", "Y").to_euler()
    lamp_e = PZ.mat_emit((1.0, 0.85, 0.6), 30); caja("tubo", (0, 2.52, cz + fh / 2 + 0.33), (1.0, 0.03, 0.02), lamp_e)
    area("ambiente", (0, -6, 4.5), 4, 60, color=(1.0, 0.85, 0.7), look=(0, 2, 2.5))
    # tarjetas blancas fuera de cuadro: el metal refleja luz (si no, refleja el terciopelo negro)
    area("brillo_pieza", (0.0, 1.5, cz + 0.55), 1.4, 120, look=(0, 2.7, cz), sy=0.5)
    area("brillo_lado", (-1.0, 1.9, cz + 0.1), 0.9, 60, look=(0, 2.7, cz))
    w = bpy.data.worlds.new("mundo"); w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.004, 0.003, 0.003, 1); sc.world = w
    FOCUS = Vector((0, 2.8, cz)); cam_d.lens = 32

    def pose(f):
        u = ease(f / max(1, a.n - 1))
        y = -8.0 + 5.0 * u
        pos = Vector((0.2 * (1 - u), y, 2.4 + 0.45 * u))
        return pos, FOCUS, 2.4

    def animar(f):
        pass
elif a.escena == "objeto":
    # objeto de contexto recortado (PNG con alfa) para flotar sobre la pared en Remotion
    sc.render.film_transparent = True
    sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGBA"
    vidrio = bpy.data.materials.new("vidrio"); vidrio.use_nodes = True
    vb = vidrio.node_tree.nodes["Principled BSDF"]; vb.inputs["Transmission Weight"].default_value = 1.0
    vb.inputs["Roughness"].default_value = 0.03; vb.inputs["IOR"].default_value = 1.47
    vb.inputs["Base Color"].default_value = (0.95, 0.97, 1.0, 1)
    agua = bpy.data.materials.new("agua"); agua.use_nodes = True
    ab = agua.node_tree.nodes["Principled BSDF"]; ab.inputs["Transmission Weight"].default_value = 1.0
    ab.inputs["Roughness"].default_value = 0.0; ab.inputs["IOR"].default_value = 1.33; ab.inputs["Base Color"].default_value = (0.75, 0.9, 1.0, 1)
    sc.cycles.transmission_bounces = 8; sc.cycles.max_bounces = 10
    o = a.cuadro  # nombre del objeto
    if o == "perfume":
        bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0)); fr = bpy.context.object; fr.scale = (1.1, 0.55, 1.3)
        bv = fr.modifiers.new("b", "BEVEL"); bv.width = 0.12; bv.segments = 6; fr.data.materials.append(vidrio)
        bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, -0.12)); liq = bpy.context.object; liq.scale = (0.98, 0.45, 0.95)
        bv = liq.modifiers.new("b", "BEVEL"); bv.width = 0.1; bv.segments = 4
        liq.data.materials.append(mat("perfume", (0.95, 0.62, 0.25), rough=0.1, spec=0.6))
        liq.active_material.node_tree.nodes["Principled BSDF"].inputs["Transmission Weight"].default_value = 0.85
        bpy.ops.mesh.primitive_cylinder_add(radius=0.16, depth=0.18, location=(0, 0, 0.74)); bpy.context.object.data.materials.append(GOLD_M)
        bpy.ops.mesh.primitive_cylinder_add(radius=0.32, depth=0.55, location=(0, 0, 1.08)); tapa = bpy.context.object
        tapa.data.materials.append(GOLD_M); bpy.ops.object.shade_smooth()
        rot = (math.radians(4), 0, math.radians(-22))
    elif o == "crema":
        bpy.ops.mesh.primitive_cylinder_add(radius=1.0, depth=0.9, vertices=96, location=(0, 0, 0)); fr = bpy.context.object
        bv = fr.modifiers.new("b", "BEVEL"); bv.width = 0.08; bv.segments = 5; bpy.ops.object.shade_smooth()
        fr.data.materials.append(mat("frasco", (0.93, 0.9, 0.86), rough=0.25, spec=0.6))
        bpy.ops.mesh.primitive_cylinder_add(radius=1.04, depth=0.42, vertices=96, location=(0, 0, 0.62)); t_ = bpy.context.object
        bv = t_.modifiers.new("b", "BEVEL"); bv.width = 0.06; bv.segments = 5; bpy.ops.object.shade_smooth(); t_.data.materials.append(GOLD_M)
        rot = (math.radians(28), 0, math.radians(10))
    elif o in ("gota", "sudor"):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.8, segments=96, ring_count=48, location=(0, 0, 0)); g = bpy.context.object
        for v in g.data.vertices:   # gota: perfil r = sin(φ)·sin(φ/2)^1.3 (punta arriba, base redonda)
            phi = math.acos(max(-1.0, min(1.0, v.co.z / 0.8)))
            k = 1.45 * math.sin(phi / 2) ** 1.3; v.co.x *= k; v.co.y *= k; v.co.z *= 1.35
        bpy.ops.object.shade_smooth(); g.data.materials.append(agua)
        if o == "sudor":
            g2 = g.copy(); g2.data = g.data.copy(); bpy.context.collection.objects.link(g2); g2.location = (1.0, 0.3, -0.5); g2.scale = (0.6, 0.6, 0.6)
        rot = (0, 0, 0)
    elif o == "tira_ph":
        bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0)); t_ = bpy.context.object; t_.scale = (0.32, 0.04, 2.6)
        t_.data.materials.append(mat("papel", (0.95, 0.94, 0.9), rough=0.8))
        for k, c in enumerate([(0.85, 0.2, 0.15), (0.95, 0.55, 0.12), (0.95, 0.85, 0.2), (0.35, 0.7, 0.3), (0.2, 0.45, 0.75)]):
            caja("ph", (0, -0.03, -0.9 + k * 0.42), (0.26, 0.02, 0.3), mat("c%d" % k, c, rough=0.7))
        rot = (math.radians(10), 0, math.radians(-28))
    else:
        raise SystemExit("objeto desconocido")
    for ob in list(sc.objects):
        if ob.type == "MESH" and ob.parent is None and ob.name not in ("ph",):
            ob.parent = root
    for ob in sc.objects:
        if ob.name.startswith("ph"): ob.parent = root
    root.rotation_euler = rot
    area("key", (3.5, -4.5, 4.5), 4, 700, color=(1.0, 0.93, 0.85), look=(0, 0, 0))
    area("fill", (-4.5, -2.5, 1.5), 5, 250, look=(0, 0, 0))
    area("rim", (-1.5, 4.0, 3.0), 2.5, 500, color=(1.0, 0.78, 0.45), look=(0, 0, 0))
    area("tira", (0.5, -5.0, 1.0), 6, 300, sy=0.25, look=(0, 0, 0))
    w = bpy.data.worlds.new("mundo"); w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.35, 0.33, 0.3, 1); sc.world = w
    sc.render.resolution_x = sc.render.resolution_y = a.res
    FOCUS = Vector((0, 0, 0.1)); cam_d.lens = 70; cam_d.dof.use_dof = False

    def pose(f):
        return FOCUS + Vector((0, -11.0, 1.6)), FOCUS, 8.0

    def animar(f):
        pass
else:
    raise SystemExit("escena desconocida")

os.makedirs(a.out, exist_ok=True)
ox = PLATA.node_tree.nodes["oxido"].outputs[0]


def colocar(f):
    animar(f)
    pos, tgt, fs = pose(f)
    cam.location = pos
    cam.rotation_euler = (tgt - pos).to_track_quat("-Z", "Y").to_euler()
    cam_d.dof.aperture_fstop = fs; cam_d.dof.focus_distance = (tgt - pos).length
    if a.oxido_fin is not None:
        ox.default_value = a.oxido + (a.oxido_fin - a.oxido) * ease(f / max(1, a.n - 1))


if a.proyeccion and a.escena == "galeria":
    # el logo vectorial se monta en Remotion sobre la vitrina vacía, siguiendo este rectángulo
    from bpy_extras.object_utils import world_to_camera_view
    import json
    h = fw * 0.86 / 2; rects = []
    for f in range(a.n):
        colocar(f); bpy.context.view_layer.update()
        pts = [world_to_camera_view(sc, cam, Vector((x, 2.9, cz + zz))) for x in (-h, h) for zz in (-h, h)]
        xs = [p.x * 1080 for p in pts]; ys = [(1 - p.y) * 1920 for p in pts]
        rects.append([round(min(xs), 2), round(min(ys), 2), round(max(xs), 2), round(max(ys), 2)])
    json.dump(rects, open(a.proyeccion, "w")); print("proyeccion", a.proyeccion)
    if a.solo_proyeccion: raise SystemExit(0)

for f in range(a.frames[0], a.frames[1] + 1):
    colocar(f)
    ext = "png" if a.escena == "objeto" else "jpg"
    sc.render.filepath = os.path.join(a.out, f"{f:04d}.{ext}")
    bpy.ops.render.render(write_still=True)
    print("frame", f, flush=True)

if a.mascara and a.escena == "muro":
    # pasada rápida: fondo como holdout + film transparente → alfa = la pieza
    for o in ocultables:
        o.is_holdout = True
    sc.render.film_transparent = True
    sc.cycles.samples = 8; sc.cycles.use_denoising = False
    sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGBA"
    md = os.path.join(a.out, "mask"); os.makedirs(md, exist_ok=True)
    for f in range(0, max(a.n, a.frames[1] + 1)):  # todas (al reanudar faltarían las primeras); salta las hechas
        if os.path.exists(os.path.join(md, f"{f:04d}.png")): continue
        colocar(f)
        sc.render.filepath = os.path.join(md, f"{f:04d}.png")
        bpy.ops.render.render(write_still=True)
        print("mask", f, flush=True)
