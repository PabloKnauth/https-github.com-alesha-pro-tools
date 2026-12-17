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


def shot(at, until, name, fg=True, depth=None, zoom=(1.0, 1.06), dim=0.0, enter="golpe", logo=False):
    sc = {"at": round(at, 3), "until": round(until, 3), "kind": "shot", "src": M + name + ".mp4", "zoom": list(zoom), "dim": dim, "enter": enter}
    if fg: sc["fg"] = M + name + "_fg.webm"
    if logo:  # logo vectorial sin fondo, montado sobre la vitrina vacía
        sc["logo"] = {"src": "paco/marca/logo_vector_oscuro.svg", "track": json.load(open(LOGO_TRACK))}
    if depth:
        depth = dict(depth); depth["at"] = round(depth.get("at", at + 0.25) - at, 3)   # relativo a la escena
        sc["depth"] = depth
    S.append(sc)


def plate(at, until, img, objects=(), zoom=(1.0, 1.05), dim=0.0, enter="golpe"):
    S.append({"at": round(at, 3), "until": round(until, 3), "kind": "plate", "img": M + img + ".jpg", "zoom": list(zoom), "dim": dim,
              "enter": enter, "objects": [dict(o, at=round(o["at"] - at, 3), **({"labelAt": round(o["labelAt"] - at, 3)} if "labelAt" in o else {})) for o in objects]})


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
    shot(t_si, t_dudas, "M4_cadena_clara", depth={"text": "NEGOCIO", "at": A("negocio", t_si) - 0.1, "color": "#1d1a16", "sub": "si tienes un"}, zoom=(1.0, 1.07))
    shot(t_dudas, t_nec, "G1_vitrina_cadena", fg=False, zoom=(1.08, 1.0), dim=0.35)
    item("chat", t_dudas, t_nec - 0.15, q="¿Por qué se puso negra? ¿Es de mala calidad? 😟", r="Es un proceso natural de la plata ✨",
         rAt=A("explicarles", t_dudas), y=1150)
    # 8 tachado
    plate(t_nec, t_te, "P_muro_oscuro", zoom=(1.0, 1.06), dim=0.25)
    item("tachado", t_nec, t_te - 0.1, bad="MALA CALIDAD", good="proceso natural", strikeAt=A("significa", t_nec), goodAt=A("calidad.", t_nec) - 0.1)
    # 9 próximo
    shot(t_te, t_sig, "M2_cadena_oxida", zoom=(1.08, 1.0), dim=0.35, fg=False)
    item("proximo", t_te + 0.2, t_sig - 0.05, kicker="PRÓXIMO VIDEO", text="Cómo conservar el brillo de tu plata", y=1360)
    item("encuesta", t_te + 0.6, t_sig - 0.05, q="¿Te ha pasado?", a1="Sí, a mí", a2="Todavía no", pickAt=A("brillo", t_te), y=640)
    # 10 cierre: el logo en la vitrina del museo
    shot(t_sig, DUR, "G3_vitrina_logo", fg=False, zoom=(1.0, 1.03), logo=True)
    item("cierre", t_sig, DUR, web="joyeriapaco.com", share="Compártelo con alguien que vende joyería")

# ---- efectos (solo myinstants) ----
sfx(0.0, "brillo_1", 0.5)
for s in S[1:]:
    sfx(s["at"] - 0.12, "whoosh_1", 0.5)
for c in C:
    sfx(c["at"] + 0.05, "click_1", 0.35)
for s in S:
    for o in s.get("objects", []):
        sfx(s["at"] + o["at"], "pop_1", 0.5)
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
