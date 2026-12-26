"""Materiales y piezas compartidos (plata con óxido, cadena, anillo con 925). Lo importan paco_blender3.py.
Antes de importar: definir paco_piezas.OXIDO0 si se quiere otro óxido inicial (por defecto 0)."""
import math
import bpy
from mathutils import Vector

OXIDO0 = 0.0
FIGARO = False  # True: la cadena es la "Cadena Figaro Diamantada 7mm" del catálogo de joyeriapaco.com (3 curb + 1 largo, diamantada)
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
    thr = N.new("ShaderNodeValue"); thr.name = "oxido"; thr.outputs[0].default_value = OXIDO0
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
    if FIGARO:  # acabado diamantado: facetas pequeñas que cortan la luz (Voronoi → relieve)
        vo = N.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 22.0
        L.new(tc.outputs["Object"], vo.inputs["Vector"])
        b2 = N.new("ShaderNodeBump"); b2.inputs["Strength"].default_value = 0.3; b2.inputs["Distance"].default_value = 0.012
        L.new(vo.outputs["Distance"], b2.inputs["Height"]); L.new(bump.outputs["Normal"], b2.inputs["Normal"])
        L.new(b2.outputs["Normal"], b.inputs["Normal"])
    return m


def mat_emit(color, s):
    m = bpy.data.materials.new("emit"); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    e = nt.nodes.new("ShaderNodeEmission"); e.inputs["Color"].default_value = (*color, 1); e.inputs["Strength"].default_value = s
    o = nt.nodes.new("ShaderNodeOutputMaterial"); nt.links.new(e.outputs[0], o.inputs[0])
    return m


PLATA = None
PLATA_LISO = None


def init(oxido=0.0):
    global PLATA, PLATA_LISO, OXIDO0, FIGARO
    OXIDO0 = oxido
    PLATA = mat_plata()
    if FIGARO:
        FIGARO = False; PLATA_LISO = mat_plata(); FIGARO = True
        PLATA_LISO.node_tree.nodes["oxido"].outputs[0].default_value = oxido
        for nd in PLATA_LISO.node_tree.nodes:  # pulido espejo pero que agarre la luz (si no, refleja el fondo oscuro)
            if nd.type == "MAP_RANGE" and abs(nd.inputs["To Min"].default_value - 0.075) < 1e-4: nd.inputs["To Min"].default_value = 0.16
        # un solo control de óxido: el del liso sigue al del diamantado
        d = PLATA_LISO.node_tree.nodes["oxido"].outputs[0].driver_add("default_value").driver
        d.type = "AVERAGE"; v = d.variables.new(); v.targets[0].id_type = "MATERIAL"; v.targets[0].id = PLATA
        v.targets[0].data_path = 'node_tree.nodes["oxido"].outputs[0].default_value'
    return PLATA


# ---------------- piezas ----------------
def eslabon(loc, rot, R=0.17, r=0.046, sx=1.45, parent=None):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, major_segments=56, minor_segments=24, location=loc)
    o = bpy.context.object; o.scale = (sx, 1, 1)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bpy.ops.object.shade_smooth(); o.rotation_euler = rot
    o.data.materials.append(PLATA)
    if parent: o.parent = parent
    return o


def figaro(parent, A=1.75, B=1.55, grupos=6):
    """Figaro: 3 eslabones curb (planos, girados ±26° sobre la tangente para trabarse) + 1 largo (2,1×), cerrada en óvalo."""
    R, r = 0.17, 0.068
    tipos = (["c", "c", "c", "l"] * grupos)
    largo = {"c": 2 * (R * 1.2 + r), "l": 2 * (R * 2.9 + r)}
    paso = [(largo[tipos[i]] + largo[tipos[(i + 1) % len(tipos)]]) / 2 - 0.19 for i in range(len(tipos))]  # traslape ≈ 1,4 alambres
    # óvalo muestreado por longitud de arco y escalado para que cierre exacto
    M = 4000; pts = [Vector((math.cos(2 * math.pi * k / M) * A, math.sin(2 * math.pi * k / M) * B, 0)) for k in range(M + 1)]
    acc = [0.0]
    for k in range(M): acc.append(acc[-1] + (pts[k + 1] - pts[k]).length)
    esc = sum(paso) / acc[-1]
    def en(sv):
        sv = sv / esc; lo, hi = 0, M
        while hi - lo > 1:
            mid = (lo + hi) // 2
            if acc[mid] < sv: lo = mid
            else: hi = mid
        t = 2 * math.pi * lo / M
        return Vector((math.cos(t) * A * esc, math.sin(t) * B * esc, 0)), math.atan2(math.cos(t) * B, -math.sin(t) * A)
    sv = 0.0
    for i, tp in enumerate(tipos):
        p, ang = en(sv)
        bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, major_segments=72, minor_segments=14, location=p)
        o = bpy.context.object; o.scale = (1.2 if tp == "c" else 2.9, 1.0, 0.55)   # sección aplanada (curb)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        bpy.ops.object.shade_smooth()
        o.rotation_euler = (math.radians(9 if i % 2 else -9), 0, ang)  # curb prensado: casi todos de frente
        o.data.materials.append(PLATA if tp == "c" or PLATA_LISO is None else PLATA_LISO); o.parent = parent
        sv += paso[i]


def cadena(parent, A=1.75, B=1.55, N=30):
    if FIGARO: return figaro(parent, A, B)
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


