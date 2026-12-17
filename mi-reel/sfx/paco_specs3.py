"""Escenas v3 (editorial) de Joyería Paco .925 para PacoPlata3.tsx, ancladas a palabras de la voz.

  python3 -I paco_specs3.py g1 voz.json paco2/voz/g1_fem.wav props.json [--offset 0.35]

Medios en public/paco3/media/ (sfx/paco_blender3.py + encode3.sh):
  M* tomas de muro (fondo .mp4 + pieza _fg.webm con alfa), G* galería, P_* paredes fijas, O_* objetos, C_* cadenas recortadas.
Reglas: anclas encadenadas en orden; nada abajo (y ≥ 1300) durante los 2,2 s del rótulo grande de capítulo.
"""
import json, re, unicodedata, argparse

ap = argparse.ArgumentParser()
ap.add_argument("guion"); ap.add_argument("voz"); ap.add_argument("wav"); ap.add_argument("out")
ap.add_argument("--offset", type=float, default=0.35)
a = ap.parse_args()
d = json.load(open(a.voz))
OFF = a.offset
W = [dict(w, s=round(w["s"] + OFF, 3), e=round(w["e"] + OFF, 3)) for w in d["words"]]
DUR = round(d["duration"] + OFF + 1.4, 2)
M = "paco3/media/"


def n(s):
    s = unicodedata.normalize("NFD", s.lower())
    return re.sub(r"[^a-z0-9.ñ]", "", "".join(c for c in s if unicodedata.category(c) != "Mn"))


def A(word, after=0.0, end=False):
    for w in W:
        if w["s"] >= after - 0.01 and n(w["w"]) == n(word):
            return w["e"] if end else w["s"]
    raise SystemExit(f"ancla no encontrada: {word} después de {after}")


P = {"voz": a.wav, "offset": OFF, "duration": DUR, "words": W, "scenes": [], "items": [], "chapters": [], "sfx": [], "keywords": [], "capY": []}
S, I, C, X = P["scenes"], P["items"], P["chapters"], P["sfx"]


LOGO_TRACK = __import__("os").path.join(__import__("os").path.dirname(__file__), "paco3_vitrina_logo_track.json")


def shot(at, until, name, fg=True, depth=None, zoom=(1.0, 1.06), dim=0.0, enter=None, logo=False, photos=()):
    sc = {"at": round(at, 3), "until": round(until, 3), "kind": "shot", "src": M + name + ".mp4", "zoom": list(zoom), "dim": dim}
    if enter: sc["enter"] = enter
    if photos: sc["photos"] = [rel(ph, at) for ph in photos]
    if fg: sc["fg"] = M + name + "_fg.webm"
    if logo:  # logo vectorial sin fondo, montado sobre la vitrina vacía
        sc["logo"] = {"src": "paco/marca/logo_vector_oscuro.svg", "track": json.load(open(LOGO_TRACK))}
    if depth:
        depth = dict(depth); depth["at"] = round(depth.get("at", at + 0.25) - at, 3)   # relativo a la escena
        sc["depth"] = depth
    S.append(sc)


def plate(at, until, img, objects=(), zoom=(1.0, 1.05), dim=0.0, enter=None, photos=()):
    S.append({"at": round(at, 3), "until": round(until, 3), "kind": "plate", "img": M + img + ".jpg", "zoom": list(zoom), "dim": dim,
              **({"enter": enter} if enter else {}), "photos": [rel(ph, at) for ph in photos], "objects": [dict(o, at=round(o["at"] - at, 3), **({"labelAt": round(o["labelAt"] - at, 3)} if "labelAt" in o else {})) for o in objects]})


def rel(ph, at):
    """foto B/N: tiempos absolutos -> relativos a la escena."""
    ph = dict(ph); ph["img"] = M + ph["img"]; ph["at"] = round(ph["at"] - at, 3)
    if "until" in ph: ph["until"] = round(ph["until"] - at, 3)
    return ph


def foto(img, x, y, w, at, rot=0, kind="marco", frm="abajo", **kw):
    return {"img": img, "x": x, "y": y, "w": w, "at": at, "rot": rot, "kind": kind, "from": frm, **kw}


def item(kind, at, until, **kw):
    I.append({"type": kind, "at": round(at, 3), "until": round(until, 3), **kw})


def cap(at, until, nn, label):
    C.append({"at": round(at, 3), "until": round(until, 3), "n": nn, "label": label})


def libre(t):
    """si t cae dentro del rótulo grande de un capítulo (2,2 s), lo retrasa."""
    for c in C:
        if c["at"] - 0.3 <= t < c["at"] + 2.2:
            return c["at"] + 2.25
    return t


def sfx(t, s, vol=0.6):
    X.append({"t": round(t, 3), "src": s, "vol": vol})


if a.guion == "g1":
    P["episode"] = "EP. 1"
    P["keywords"] = ["negra", "mala", "calidad", "calidad.", "calidad?", "azufre", "natural", "ph", "sudoracion,", "humedad,", "perfumes",
                     "cosmeticos", "acelerar", "oscurecerse", "rapido", ".925", "negocio", "clientes", "necesariamente", "brillo", "siguenos"]
    t_aqui, t_la = A("Aquí"), A("La")
    t_ademas = A("Además,"); t_poreso = A("Por", t_ademas); t_incluso = A("Incluso", t_poreso); t_si = A("Si", t_incluso)
    t_dudas = A("dudas", t_si); t_nec = A("necesariamente", t_dudas); t_te = A("¿Te", t_nec); t_sig = A("Síguenos", t_te)
    # capítulos (rótulo grande 2,2 s abajo a la izquierda, luego etiqueta arriba)
    cap(t_la, t_ademas - 0.1, "1", "¿POR QUÉ SE PONE NEGRA?")
    cap(t_ademas, t_poreso - 0.1, "2", "LO QUE LA ACELERA")
    cap(t_poreso, t_incluso - 0.1, "3", "CADA PIEL ES DISTINTA")
    cap(t_incluso, t_si - 0.1, "4", "INCLUSO LA .925")
    cap(t_si, t_te - 0.1, "5", "PARA TU NEGOCIO")
    # 1 gancho: cadena negra delante de "NEGRA" gigante
    shot(0, t_aqui, "M1_cadena_negra", depth={"text": "NEGRA", "at": A("negra") - 0.15, "sub": "¿tu plata se puso…"}, zoom=(1.0, 1.1), enter="corte")
    item("sello", A("mala"), A("calidad?", end=True) + 0.5, text="¿MALA CALIDAD?", y=1420)
    # 2 serie: vitrina del museo
    shot(t_aqui, t_la, "G1_vitrina_cadena", fg=False, zoom=(1.0, 1.04))
    item("titulo", t_aqui + 0.35, t_la - 0.05, kicker="EL MUNDO DE LA PLATA · EP. 1", title="¿Por qué se pone negra la plata?", y=1360)
    # 3 azufre: la cadena se oscurece; "AZUFRE" detrás
    shot(t_la, t_ademas, "M2_cadena_oxida", depth={"text": "AZUFRE", "at": A("azufre")}, zoom=(1.0, 1.08))
    item("nota", libre(A("natural")), A("compuestos") - 0.1, text="Es un proceso natural")
    item("particulas", A("compuestos"), t_ademas - 0.1)
    item("formula", libre(A("azufre") + 0.5), t_ademas - 0.1, text="Ag + S → Ag₂S", sub="sulfuro de plata: la capa oscura")
    # 4 factores: objetos reales sobre la pared con luz de ventana
    plate(t_ademas, t_poreso, "P_muro_claro", objects=[
        {"img": M + "O_tira_ph.png", "x": 250, "y": 700, "w": 330, "at": A("pH", t_ademas), "rot": -8, "label": "pH de la piel", "dark": True},
        {"img": M + "O_sudor.png", "x": 820, "y": 660, "w": 300, "at": A("sudoración,"), "rot": 6, "label": "sudoración", "dark": True},
        {"img": M + "O_gota.png", "x": 540, "y": 930, "w": 280, "at": A("humedad,"), "label": "humedad", "dark": True},
        {"img": M + "O_perfume.png", "x": 270, "y": 1180, "w": 380, "at": A("perfumes"), "rot": -6, "label": "perfumes", "dark": True},
        {"img": M + "O_crema.png", "x": 810, "y": 1170, "w": 360, "at": A("cosméticos"), "rot": 5, "label": "cosméticos", "dark": True}],
        zoom=(1.04, 1.0))
    item("flecha", A("acelerar"), t_poreso - 0.1, text="¡LO ACELERAN!", dark=True, y=1470)
    # 5 cada persona: misma cadena, dos resultados
    plate(t_poreso, t_incluso, "P_muro_oscuro", objects=[
        {"img": M + "C_cadena_limpia.png", "x": 280, "y": 960, "w": 500, "at": t_poreso + 0.2},
        {"img": M + "C_cadena_negra.png", "x": 800, "y": 960, "w": 500, "at": t_poreso + 0.45}], zoom=(1.0, 1.06))
    item("comparar", t_poreso + 0.3, t_incluso - 0.1, la="Persona A", lb="Persona B", fastAt=A("rápido", t_poreso))
    # 6 incluso la .925: anillo delante de ".925"
    shot(t_incluso, t_si, "M3_anillo_claro", depth={"text": ".925", "at": A(".925", t_incluso) - 0.1, "color": "#1d1a16", "sub": "incluso la plata"}, zoom=(1.0, 1.08))
    item("sello925", libre(A("cambio", t_incluso) - 0.6), t_si - 0.1, sub="92.5 % PLATA PURA", colorAt=A("cambio", t_incluso), y=1420)
    # 7 negocio
    t_f = libre(A("negocio", t_si) + 0.3)
    shot(t_si, t_dudas, "M4_cadena_clara", depth={"text": "NEGOCIO", "at": A("negocio", t_si) - 0.1, "color": "#1d1a16", "sub": "si tienes un"}, zoom=(1.0, 1.07),
         photos=[foto("F_collar3.jpg", 90, 1330, 330, t_f, rot=-6, frm="izq"), foto("F_manos2.jpg", 660, 1300, 330, t_f + 0.3, rot=5, frm="der")])
    shot(t_dudas, t_nec, "G1_vitrina_cadena", fg=False, zoom=(1.08, 1.0), dim=0.35)
    item("chat", t_dudas, t_nec - 0.15, q="¿Por qué se puso negra? ¿Es de mala calidad? 😟", r="Es un proceso natural de la plata ✨",
         rAt=A("explicarles", t_dudas), y=1150)
    # 8 tachado
    plate(t_nec, t_te, "P_muro_oscuro", zoom=(1.0, 1.06), dim=0.25, photos=[
        foto("F_collar1.jpg", 90, 1230, 400, t_nec + 0.3, rot=-5, frm="izq"),
        foto("F_modelo.png", 520, 1330, 500, t_nec + 0.6, rot=4, kind="recorte", frm="der")])
    item("tachado", t_nec, t_te - 0.1, bad="MALA CALIDAD", good="proceso natural", strikeAt=A("significa", t_nec), goodAt=A("calidad.", t_nec) - 0.1)
    # 9 próximo
    shot(t_te, t_sig, "M2_cadena_oxida", zoom=(1.08, 1.0), dim=0.35, fg=False)
    item("proximo", t_te + 0.2, t_sig - 0.05, kicker="PRÓXIMO VIDEO", text="Cómo conservar el brillo de tu plata", y=1360)
    item("encuesta", t_te + 0.6, t_sig - 0.05, q="¿Te ha pasado?", a1="Sí, a mí", a2="Todavía no", pickAt=A("brillo", t_te), y=640)
    # 10 cierre: el logo en la vitrina del museo
    shot(t_sig, DUR, "G3_vitrina_logo", fg=False, zoom=(1.0, 1.03), logo=True)
    item("cierre", t_sig, DUR, web="joyeriapaco.com", share="Compártelo con alguien que vende joyería")

elif a.guion == "g2":
    P["episode"] = "EP. 2"
    P["keywords"] = ["brillo", "cinco", "consejos", "perfumes,", "cremas", "cosmeticos.", "piscina,", "cloro", "seco", "humedad.",
                     "separado", "rayones,", "limpieza", "abrasivas.", "clientes", "clientes.", "confianza", "negocio.", "guarda", "comparte"]
    t_estos = A("Estos")
    t_n = [A("Número")]
    for _ in range(3): t_n.append(A("Número", t_n[-1] + 0.5))
    t_n.append(A("número", t_n[-1] + 0.5))           # "Y número cinco"
    t_si = A("Si", t_n[4]); t_gu = A("Guarda", t_si); t_sig = A("Sigue", t_gu)
    t_es = A("es", A("clientes", t_si)); t_gen = A("generar", t_si)
    labels = ["PERFUME PRIMERO", "FUERA DE LA PISCINA", "LUGAR SECO", "CADA PIEZA APARTE", "LIMPIEZA ADECUADA"]
    ends = t_n[1:] + [t_si]
    for k in range(5):
        cap(t_n[k], ends[k] - 0.1, str(k + 1), labels[k])
    cap(t_si, t_gu - 0.1, "★", "PARA TU NEGOCIO")
    # 1 gancho
    shot(0, t_estos, "M4_cadena_clara", depth={"text": "BRILLO", "at": A("brillo") - 0.15, "color": "#1d1a16", "sub": "¿quieres conservar su"},
         zoom=(1.0, 1.1), enter="corte")
    item("sello", A("tiempo?") - 0.2, t_estos - 0.05, text="5 CONSEJOS", y=1420)
    # 2 serie
    shot(t_estos, t_n[0], "G2_vitrina_anillo", fg=False, zoom=(1.0, 1.05))
    item("titulo", t_estos + 0.3, t_n[0] - 0.05, kicker="EL MUNDO DE LA PLATA · EP. 2", title="5 consejos para conservar el brillo", y=1360)
    item("encuesta", t_estos + 0.4, t_n[0] - 0.05, q="¿Se te opaca la plata?", a1="Sí, seguido", a2="Casi nunca", pickAt=A("diferencia.") - 0.2, y=640)
    # 3 perfume y crema primero
    plate(t_n[0], t_n[1], "P_muro_claro", objects=[
        {"img": M + "O_perfume.png", "x": 290, "y": 820, "w": 400, "at": A("perfumes,"), "rot": -6, "label": "perfume", "dark": True},
        {"img": M + "O_crema.png", "x": 800, "y": 860, "w": 380, "at": A("cremas"), "rot": 5, "label": "crema", "dark": True}],
        photos=[foto("F_collar2.jpg", 330, 470, 420, t_n[0] + 0.15, rot=-3, frm="der", until=A("perfumes,") - 0.15)], zoom=(1.0, 1.05))
    item("consejo", libre(t_n[0] + 0.3), ends[0] - 0.1, n=1, total=5, title="Primero perfume y crema, después la joya", mark="check", markAt=A("cosméticos."))
    # 4 piscina: el cloro la oscurece
    shot(t_n[1], t_n[2], "M2_cadena_oxida", depth={"text": "CLORO", "at": A("cloro") - 0.1, "sub": "cuidado con el"}, zoom=(1.0, 1.08),
         photos=[foto("F_manos1.jpg", 300, 500, 480, t_n[1] + 0.15, rot=3, frm="izq", until=A("cloro") - 0.3)])
    item("consejo", libre(t_n[1] + 0.3), ends[1] - 0.1, n=2, total=5, title="Quítatela antes de entrar a la piscina", mark="x", markAt=A("cloro") + 0.3)
    # 5 lugar seco
    plate(t_n[2], t_n[3], "P_muro_oscuro", objects=[
        {"img": M + "O_gota.png", "x": 760, "y": 760, "w": 300, "at": A("humedad."), "rot": 8, "label": "humedad", "dark": False}],
        photos=[foto("F_caja.jpg", 90, 520, 470, t_n[2] + 0.25, rot=-4, frm="izq")], zoom=(1.05, 1.0))
    item("consejo", libre(t_n[2] + 0.3), ends[2] - 0.1, n=3, total=5, title="Guárdala en un lugar seco", mark="check", markAt=A("seco"))
    # 6 cada pieza aparte
    plate(t_n[3], t_n[4], "P_muro_claro", objects=[
        {"img": M + "C_cadena_limpia.png", "x": 300, "y": 820, "w": 440, "at": A("cada", t_n[3]), "rot": -6},
        {"img": M + "C_anillo.png", "x": 800, "y": 840, "w": 320, "at": A("separado"), "rot": 8}], zoom=(1.0, 1.06))
    item("flecha", A("rayones,"), t_n[4] - 0.1, text="SIN RAYONES NI ENREDOS", dark=True, y=1180)
    item("consejo", libre(t_n[3] + 0.3), ends[3] - 0.1, n=4, total=5, title="Cada pieza por separado", mark="check", markAt=A("separado"))
    # 7 limpieza
    t_tipo = A("tipo", t_n[4])
    shot(t_n[4], t_tipo, "M5_anillo_oscuro", depth={"text": "LIMPIEZA", "at": A("limpieza") - 0.1, "sub": "la correcta"}, zoom=(1.0, 1.08))
    plate(t_tipo, t_si, "P_muro_oscuro", photos=[foto("F_pulido.jpg", 250, 470, 580, t_tipo + 0.05, rot=-2, frm="abajo")], zoom=(1.0, 1.06))
    item("consejo", libre(t_n[4] + 0.3), ends[4] - 0.1, n=5, total=5, title="Limpieza adecuada, nada abrasivo", mark="check", markAt=A("adecuados"))
    # 8 negocio
    shot(t_si, t_es, "M6_duo_claro", depth={"text": "CLIENTES", "at": A("clientes", t_si) - 0.1, "color": "#1d1a16", "sub": "compártelo con tus"}, zoom=(1.0, 1.07))
    plate(t_es, t_gu, "P_muro_oscuro", photos=[
        foto("F_manos2.jpg", 70, 470, 440, t_es + 0.1, rot=-5, frm="izq"),
        foto("F_collar1.jpg", 560, 560, 440, t_es + 0.45, rot=4, frm="der")], zoom=(1.0, 1.06))
    item("chat", t_es + 0.2, t_gen - 0.15, q="¿Cómo la cuido para que no pierda su brillo? 🤔", r="¡Te comparto 5 consejos! ✨",
         rAt=A("experiencia", t_es), y=1250)
    item("nota", t_gen, t_gu - 0.1, text="Genera confianza en tu negocio", y=1430)
    # 9 próximo
    shot(t_gu, t_sig, "M4_cadena_clara", zoom=(1.08, 1.0), dim=0.35, fg=False)
    item("proximo", t_gu + 0.2, t_sig - 0.05, kicker="PRÓXIMO VIDEO", text="¿Qué significa el .925 de tu plata?", y=1360)
    # 10 cierre
    shot(t_sig, DUR, "G3_vitrina_logo", fg=False, zoom=(1.0, 1.03), logo=True)
    item("cierre", t_sig, DUR, web="joyeriapaco.com", share="Guárdalo y compártelo con tus clientes")

elif a.guion == "g3":
    P["episode"] = "EP. 3"
    P["keywords"] = [".925", "92.5", "7.5", "pura", "cobre.", "100", "blando,", "deformarse.", "resistencia", "durabilidad,", "anillos,",
                     "cadenas,", "pulseras,", "aretes", "estandares", "reconocidos", "valor", "asesoria", "especialistas", "mayoreo.", "siguenos"]
    t_en = A("en"); t_este = A("Este"); t_pero = A("Pero,"); t_porque = A("Porque"); t_al = A("Al", t_porque)
    t_ideal = A("ideal"); t_poreso = A("Por", t_ideal); t_con = A("Conocer"); t_enJ = A("En", t_con); t_desc = A("Descubre")
    t_9252 = A(".925", t_poreso); t_metal = A("metal", t_porque)
    cap(A("compuesta"), t_pero - 0.1, "1", "¿QUÉ SIGNIFICA?")
    cap(t_pero, t_al - 0.1, "2", "¿POR QUÉ NO 100 % PURA?")
    cap(t_al, t_poreso - 0.1, "3", "MÁS RESISTENCIA")
    cap(t_poreso, t_con - 0.1, "4", "UN ESTÁNDAR MUNDIAL")
    cap(t_con, t_enJ - 0.1, "5", "PARA TU NEGOCIO")
    # 1 gancho
    shot(0, t_este, "M3_anillo_claro", depth={"text": ".925", "at": A(".925") - 0.15, "color": "#1d1a16", "sub": "¿qué significa el"},
         zoom=(1.0, 1.1), enter="corte")
    item("sello", A("aparece"), t_este + 0.3, text="EN TU JOYERÍA", y=1420)
    # 2 composición
    plate(t_este, t_pero, "P_muro_oscuro", photos=[foto("F_manos2.jpg", 250, 470, 580, t_este + 0.15, rot=-2, frm="abajo", until=A("92.5") - 0.2)],
          objects=[{"img": M + "C_anillo.png", "x": 540, "y": 760, "w": 520, "at": A("92.5") - 0.1}], zoom=(1.0, 1.06))
    item("titulo", t_este + 0.2, A("compuesta") - 0.1, kicker="EL MUNDO DE LA PLATA · EP. 3", title="¿Qué significa el .925?", y=1360)
    item("composicion", libre(A("compuesta")), t_pero - 0.1, aAt=A("92.5"), bAt=A("7.5"), cuAt=A("cobre."), y=1180)
    # 3 ¿por qué no 100 %?
    shot(t_pero, t_metal, "M4_cadena_clara", depth={"text": "100 %", "at": A("100") - 0.1, "color": "#1d1a16", "sub": "¿por qué no plata"}, zoom=(1.0, 1.08))
    plate(t_metal, t_al, "P_muro_claro", photos=[foto("F_modelo.png", 110, 560, 860, t_metal + 0.1, rot=-3, kind="recorte", frm="abajo")], zoom=(1.05, 1.0))
    item("dureza", libre(t_pero + 0.3), t_ideal - 0.1, softAt=A("blando,"), resAt=A("resistencia"), y=1150)
    # 4 resistencia
    shot(t_al, t_ideal, "M5_anillo_oscuro", depth={"text": "RESISTE", "at": A("resistencia") - 0.1, "sub": "mayor"}, zoom=(1.0, 1.08))
    # 5 usos
    plate(t_ideal, t_poreso, "P_muro_claro", photos=[
        foto("F_anillo.jpg", 40, 480, 330, A("anillos,") - 0.15, rot=-6, frm="izq"),
        foto("F_collar3.jpg", 375, 520, 330, A("cadenas,") - 0.15, rot=2, frm="abajo"),
        foto("F_pulsera.jpg", 710, 470, 330, A("pulseras,") - 0.15, rot=6, frm="der")], zoom=(1.0, 1.05))
    item("usos", t_ideal, t_poreso - 0.1, y=1150, list=[{"label": "Anillos", "at": A("anillos,")}, {"label": "Cadenas", "at": A("cadenas,")},
         {"label": "Pulseras", "at": A("pulseras,")}, {"label": "Aretes", "at": A("aretes")}, {"label": "Accesorios", "at": A("accesorios.")}])
    # 6 estándar
    shot(t_poreso, t_con, "G2_vitrina_anillo", fg=False, zoom=(1.0, 1.06))
    item("sello925", libre(t_9252 - 0.1), t_con - 0.1, sub="Estándar reconocido", sub2="en el mundo de la joyería", y=1360)
    # 7 negocio
    t_br = A("brindar", t_con)
    shot(t_con, t_br, "M6_duo_claro", depth={"text": "VALOR", "at": A("valor") - 0.1, "color": "#1d1a16", "sub": "comunica el"}, zoom=(1.0, 1.07))
    item("chat", libre(A("asesoría") - 1.0), t_enJ - 0.15, q="¿Por qué conviene la plata .925? 🤔", r="Es más resistente y duradera ✨", rAt=A("asesoría"), y=1250)
    plate(t_br, t_desc, "P_muro_oscuro", photos=[
        foto("F_aretes.jpg", 70, 470, 450, t_br + 0.1, rot=-4, frm="izq"),
        foto("F_collar2.jpg", 560, 600, 430, t_br + 0.4, rot=5, frm="der")], zoom=(1.0, 1.06))
    item("nota", t_enJ + 0.3, t_desc - 0.1, kicker="JOYERÍA PACO PLATA", text="Especialistas en plata al mayoreo", y=1420)
    # 8 cierre
    shot(t_desc, DUR, "G3_vitrina_logo", fg=False, zoom=(1.0, 1.03), logo=True)
    item("cierre", t_desc, DUR, web="joyeriapaco.com", share="Síguenos para aprender más de la plata")

# ---- efectos (solo myinstants) ----
sfx(0.0, "brillo_1", 0.5)
for s in S[1:]:
    sfx(s["at"] - 0.12, "whoosh_1", 0.5)
for c in C:
    sfx(c["at"] + 0.05, "click_1", 0.35)
for s in S:
    for o in s.get("objects", []):
        sfx(s["at"] + o["at"], "pop_1", 0.5)
    for ph in s.get("photos", []):
        sfx(s["at"] + ph["at"], "whoosh_2", 0.35)
    if s.get("depth"):
        sfx(s["at"] + s["depth"]["at"], "whoosh_4", 0.35)
for it in I:
    t = it["type"]
    if t == "sello": sfx(it["at"], "pop_1", 0.6)
    if t == "encuesta": sfx(it["at"] + 0.2, "pop_1", 0.4); sfx(it["pickAt"], "click_1", 0.5)
    if t in ("formula", "sello925", "proximo", "nota"): sfx(it["at"], "ding_1", 0.4)
    if t == "flecha": sfx(it["at"], "subida_1", 0.4)
    if t == "comparar": sfx(it["fastAt"], "pop_1", 0.5)
    if t == "chat": sfx(it["at"] + 0.1, "pop_1", 0.45); sfx(it["rAt"], "pop_1", 0.45)
    if t == "consejo": sfx(it["at"], "click_1", 0.4); sfx(it["markAt"], "pop_1" if it["mark"] == "check" else "whoosh_2", 0.5)
    if t == "usos":
        for u in it["list"]: sfx(u["at"], "pop_1", 0.4)
    if t in ("composicion", "dureza"): sfx(it["at"], "ding_1", 0.4)
    if t == "tachado": sfx(it["strikeAt"], "whoosh_2", 0.5); sfx(it["goodAt"], "ding_1", 0.45)
    if t == "cierre": sfx(it["at"] + 0.4, "brillo_1", 0.5); sfx(it["at"] + 1.0, "pop_1", 0.45)
for z in S + I + C:
    assert z["until"] > z["at"], f"rango invertido: {z}"
for i_ in range(1, len(S)):
    assert abs(S[i_]["at"] - S[i_ - 1]["until"]) < 0.01, f"hueco entre escenas: {S[i_ - 1]['at']} {S[i_]['at']}"
for s_ in S:
    if s_["kind"] == "shot" and s_["until"] - s_["at"] > 8.0:
        print("aviso: toma > 8 s (se queda quieta al final):", s_["src"], s_["at"])
json.dump(P, open(a.out, "w"), ensure_ascii=False, indent=1)
print(a.out, "dur", DUR, "escenas", len(S), "elementos", len(I), "sfx", len(X))
