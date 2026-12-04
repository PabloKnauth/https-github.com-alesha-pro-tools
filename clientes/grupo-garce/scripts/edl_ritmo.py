"""Dos montajes a ritmo (inicio de la canción del cliente) con tomas elegidas por nitidez/estabilidad/sin manos.
Escribe ritmo2/tomas_{v}.json (para tomas.py), ritmo2/props_{v}.json (GarceRitmo) y ritmo2/sfx_{v}.json (eventos de sonido).
"""
import json, sys
R = "/home/user/https-github.com-alesha-pro-tools/clientes/grupo-garce/trabajo"
FU = {"amen": {"clip": f"{R}/crudos/amen_7393.MOV"}, "omar": {"clip": f"{R}/crudos/omar_bano.MOV"},
      "v1": {"clip": f"{R}/crudos/v1_1.MOV", "vf": "crop=777:1382:0:538"}, "a2": {"clip": f"{R}/crudos/a2_7420.MOV"}}
AGUA = {"hsv": [[96, 140, 70], [126, 255, 255]], "sin_cielo": True, "color": "#CFF0FF", "fuerza": 0.30, "borde": 0.5}
PASTO = {"hsv": [[28, 45, 40], [85, 255, 255]], "color": "#F2FFC4", "fuerza": 0.26, "borde": 0.5}
FPS = 30; END = 24.96
F = lambda t: round(t * FPS)
W = lambda *ws: [{"text": t, "kind": k} for k, t in ws]


def build(v, cuts, texts, extra):
    tomas, shots, sfx, trips = [], [], [], []
    for j, c in enumerate(cuts):
        t0 = c["t"]; nx = [d["t"] for d in cuts[j + 1:] if d["t"] - t0 > 0.01]; t1 = nx[0] if nx else END
        if c.get("trip"): t0 = round(t0, 2)
        n = F(t1) - F(t0); sid = f"{v}_{j:02d}"
        tm = {"id": sid, "k": c["k"], "ini": c["ini"], "cuadros": n, "vel": c.get("vel", 1.0)}
        if c.get("brillo"): tm["brillo"] = c["brillo"]
        tomas.append(tm)
        if c.get("trip"):
            if trips and trips[-1][0] == F(t0): trips[-1][2].append(sid)
            else: trips.append([F(t0), n, [sid]])
            continue
        sh = {"src": f"replica/ritmo2/{sid}.mp4", "from": F(t0), "dur": n, "zoom": c.get("zoom", [1.03, 1.1])}
        for key in ("pan", "sacude", "rgb"):
            if key in c: sh[key] = c[key]
        if c.get("in"): sh["inA"] = {"kind": c["in"][0], "frames": c["in"][1]}
        if c.get("out"): sh["outA"] = {"kind": c["out"][0], "frames": c["out"][1]}
        shots.append(sh)
        k = (c.get("in") or ["corte"])[0]
        if k.startswith("barrido") or k == "zoom": sfx.append({"t": t0, "tipo": "whoosh"})
        if c.get("rgb") or c.get("sacude"): sfx.append({"t": t0, "tipo": "golpe"})
    props = {"durationInFrames": F(END), "audio": f"replica/ritmo2/mix_{v}.wav", "shots": shots, "texts": [], "flashes": [],
             "leaks": [], "strobes": [], "trips": [], "fadeIn": 8, "fadeOut": 20}
    for t in texts:
        props["texts"].append({"from": F(t[0]), "dur": F(t[1]) - F(t[0]), "lines": t[2], "y": t[3], "anim": t[4], "size": t[5] if len(t) > 5 else 86})
    for kind, arr in extra.items():
        if kind.startswith("_"): continue
        for e in arr:
            if kind == "trips":
                props["trips"].append({"from": F(e[0]), "dur": F(e[1]) - F(e[0]), "srcs": [f"replica/ritmo2/{s}.mp4" for s in e[2]]})
            else:
                props[kind].append({"f": F(e[0]), "frames": e[1], **({"peak": e[2]} if len(e) > 2 else {})})
                if kind == "flashes" and (len(e) < 3 or e[2] > 0.6): sfx.append({"t": e[0], "tipo": "impacto"})
    for f0, n, ids in trips: props["trips"].append({"from": f0, "dur": n, "srcs": [f"replica/ritmo2/{i}.mp4" for i in ids]})
    sfx += extra.get("_sfx", [])
    json.dump({"fuentes": FU, "tomas": tomas}, open(f"{R}/ritmo2/tomas_{v}.json", "w"), indent=0)
    json.dump(props, open(f"{R}/ritmo2/props_{v}.json", "w"), ensure_ascii=False)
    json.dump(sfx, open(f"{R}/ritmo2/sfx_{v}.json", "w"))
    print(v, len(tomas), "tomas,", len(shots), "en línea,", len(props["texts"]), "títulos,", len(sfx), "efectos de sonido")


# ---------------- VERSIÓN A: cinemática (intro con rampas y luz; desde el drop, un corte por golpe) ----------------
BI, BO = ["barrido-izq", 4], ["barrido-izq", 3]
BIr, BOr = ["barrido-der", 4], ["barrido-der", 3]
A = [
    dict(t=0.00, k="a2", ini=0.0, zoom=[1.0, 1.12]),
    dict(t=2.21, k="v1", ini=4.6, zoom=[1.02, 1.12], in_=None, out=BO),
    dict(t=3.97, k="v1", ini=17.6, in_=BI, out=["zoom", 4]),
    dict(t=5.09, k="v1", ini=21.2, zoom=[1.0, 1.1], **{"in": ["zoom", 6]}, out=BOr),
    dict(t=6.94, k="v1", ini=34.2, vel=0.72, **{"in": BIr}, out=["fundido", 3]),
    dict(t=8.36, k="omar", ini=0.2, vel=0.5, zoom=[1.0, 1.06], **{"in": ["golpe", 7]}, sacude=6),
    dict(t=9.45, k="v1", ini=77.9, brillo=PASTO, zoom=[1.0, 1.08], **{"in": BI}, out=BO, sacude=6),
    dict(t=11.22, k="amen", ini=12.6, vel=[1.0, 2.6], zoom=[1.0, 1.25], **{"in": BI}, out=["zoom", 6]),
    dict(t=12.68, k="amen", ini=16.9, brillo=AGUA, zoom=[1.0, 1.12], **{"in": ["golpe", 8]}, sacude=8, rgb=6),
    dict(t=14.12, k="amen", ini=22.0, brillo=AGUA, **{"in": BI}, out=BO),
    dict(t=14.84, k="amen", ini=24.1, vel=0.85, **{"in": BI}, sacude=4),
    dict(t=15.56, k="amen", ini=29.9, **{"in": ["golpe", 6]}, out=BOr),
    dict(t=16.28, k="amen", ini=8.4, **{"in": BIr}),
    dict(t=17.00, k="amen", ini=6.1, **{"in": ["golpe", 6]}, out=BO),
    dict(t=17.74, k="amen", ini=34.6, **{"in": BI}),
    dict(t=18.46, k="amen", ini=45.1, **{"in": ["golpe", 6]}, out=["zoom", 4]),
    dict(t=19.16, k="amen", ini=50.0, zoom=[1.0, 1.12], **{"in": ["zoom", 5]}, sacude=6, rgb=5),
    dict(t=20.62, k="amen", ini=1.4, **{"in": BIr}, sacude=6, rgb=4),
    dict(t=21.34, k="amen", ini=19.4, brillo=AGUA, **{"in": ["golpe", 4]}),
    dict(t=21.71, k="amen", ini=15.0, **{"in": ["golpe", 4]}, rgb=4),
    dict(t=22.06, k="omar", ini=5.0, **{"in": ["golpe", 4]}, rgb=4),
    dict(t=22.43, k="a2", ini=0.4, vel=0.9, zoom=[1.14, 1.0], **{"in": ["zoom", 7]}),
]
for c in A:
    if "in_" in c: c.pop("in_")
TXT_A = [
    (0.35, 2.15, [W(("fina", "Conoce")), W(("acento", "cada espacio"))], 0.42, "desenfoque", 80),
    (5.30, 6.90, [W(("clave", "Sala")), W(("acento", "y comedor"))], 0.30, "barrido"),
    (7.05, 8.30, [W(("clave", "Cocina"))], 0.30, "barrido"),
    (8.45, 9.40, [W(("clave", "Baño"))], 0.30, "letras"),
    (9.55, 11.15, [W(("fina", "Área")), W(("clave", "verde"))], 0.30, "barrido"),
    (12.75, 14.05, [W(("acento", "Las")), W(("clave", "amenidades"))], 0.40, "desenfoque", 78),
    (15.60, 16.95, [W(("fina", "Casa")), W(("clave", "Club"))], 0.30, "letras"),
    (19.20, 20.55, [W(("clave", "Gimnasio"))], 0.30, "barrido"),
    (22.60, 24.90, [W(("fina", "Grupo")), W(("clave", "Garce")), W(("acento", "Querétaro"))], 0.44, "desenfoque", 84),
]
EX_A = {"leaks": [(2.0, 16), (8.2, 14), (22.3, 18)], "flashes": [(12.68, 9, 0.95), (19.16, 5, 0.5), (21.71, 3, 0.6), (22.06, 3, 0.6)],
        "strobes": [(12.3, 11)], "_sfx": [{"t": 11.22, "tipo": "riser", "dur": 1.46}, {"t": 22.43, "tipo": "whoosh"}]}

# ---------------- VERSIÓN B: energética (corte por golpe desde el inicio, trípticos, RGB y sacudidas) ----------------
B = [
    dict(t=0.00, k="a2", ini=0.2, zoom=[1.25, 1.05], **{"in": ["zoom", 8]}),
    dict(t=1.09, k="amen", ini=1.0, **{"in": BI}, out=BO),
    dict(t=1.83, k="amen", ini=6.1, **{"in": BI}),
    dict(t=2.21, k="amen", ini=8.4, **{"in": ["golpe", 5]}, sacude=5, rgb=5),
    dict(t=2.58, k="amen", ini=13.4, vel=1.3, **{"in": BIr}, out=BOr),
    dict(t=3.27, k="v1", ini=4.9, **{"in": BIr}),
    dict(t=3.97, k="v1", ini=17.8, **{"in": ["golpe", 5]}, sacude=5, rgb=5),
    dict(t=4.74, k="v1", ini=21.4, **{"in": BI}),
    dict(t=5.09, k="v1", ini=33.2, **{"in": ["golpe", 5]}, rgb=5),
    dict(t=5.48, k="omar", ini=1.0, vel=0.6, **{"in": BIr}),
    dict(t=6.22, k="v1", ini=63.0, brillo=PASTO, **{"in": BI}, out=["sube", 4]),
    dict(t=6.94, k="v1", ini=21.6, trip=True), dict(t=6.94 + 0.001, k="v1", ini=34.2, vel=0.6, trip=True),
    dict(t=6.94 + 0.002, k="omar", ini=3.0, trip=True),
    dict(t=8.36, k="amen", ini=34.6, **{"in": ["sube", 6]}),
    dict(t=9.08, k="amen", ini=45.1, **{"in": BI}),
    dict(t=9.45, k="amen", ini=49.4, vel=[1.0, 1.6], **{"in": ["golpe", 5]}, sacude=5, rgb=5),
    dict(t=10.50, k="amen", ini=24.1, **{"in": BIr}),
    dict(t=11.22, k="amen", ini=12.6, vel=[1.0, 3.0], zoom=[1.0, 1.3], **{"in": ["golpe", 5]}, out=["zoom", 6], rgb=4),
    dict(t=12.68, k="amen", ini=16.9, brillo=AGUA, zoom=[1.0, 1.14], **{"in": ["zoom", 7]}, sacude=9, rgb=7),
    dict(t=14.12, k="amen", ini=22.0, brillo=AGUA, **{"in": ["golpe", 4]}),
    dict(t=14.48, k="amen", ini=19.6, brillo=AGUA, **{"in": ["golpe", 4]}, rgb=3),
    dict(t=14.84, k="amen", ini=24.3, **{"in": BI}),
    dict(t=15.56, k="amen", ini=29.9, **{"in": BIr}),
    dict(t=16.28, k="amen", ini=50.2, trip=True), dict(t=16.28 + 0.001, k="amen", ini=45.3, trip=True),
    dict(t=16.28 + 0.002, k="amen", ini=8.6, trip=True),
    dict(t=17.74, k="amen", ini=48.6, **{"in": ["zoom", 5]}),
    dict(t=18.46, k="amen", ini=4.2, **{"in": BI}),
    dict(t=19.16, k="amen", ini=1.4, **{"in": ["golpe", 5]}, sacude=6, rgb=6),
    dict(t=19.90, k="v1", ini=5.5, **{"in": BIr}),
    dict(t=20.62, k="v1", ini=78.2, brillo=PASTO, **{"in": ["golpe", 5]}, sacude=5, rgb=5),
    dict(t=21.34, k="v1", ini=22.2, **{"in": ["golpe", 3]}),
    dict(t=21.71, k="v1", ini=33.4, **{"in": ["golpe", 3]}, rgb=4),
    dict(t=22.06, k="omar", ini=6.0, **{"in": ["golpe", 3]}, rgb=4),
    dict(t=22.43, k="a2", ini=0.3, vel=0.9, zoom=[1.2, 1.0], **{"in": ["zoom", 7]}),
]
TXT_B = [
    (0.20, 1.05, [W(("clave", "Vive"))], 0.40, "letras", 80),
    (1.15, 2.15, [W(("acento", "cada")), W(("clave", "espacio"))], 0.40, "letras", 80),
    (3.30, 5.05, [W(("fina", "Tu")), W(("clave", "casa"))], 0.30, "barrido"),
    (7.00, 8.30, [W(("fina", "Sala")), W(("acento", "cocina")), W(("fina", "baño"))], 0.50, "desenfoque", 74),
    (12.75, 14.05, [W(("clave", "Amenidades"))], 0.40, "desenfoque", 74),
    (15.60, 16.25, [W(("fina", "Casa")), W(("clave", "Club"))], 0.30, "letras"),
    (17.78, 18.42, [W(("clave", "Gym"))], 0.30, "letras"),
    (22.60, 24.90, [W(("fina", "Grupo")), W(("clave", "Garce")), W(("acento", "Querétaro"))], 0.44, "desenfoque", 84),
]
EX_B = {"flashes": [(0.0, 6, 0.8), (2.21, 3, 0.55), (3.97, 3, 0.55), (9.45, 3, 0.5), (12.68, 9, 0.95), (19.16, 4, 0.6), (20.62, 4, 0.55),
                    (21.34, 2, 0.4), (21.71, 2, 0.5), (22.06, 2, 0.5)],
        "leaks": [(6.8, 14), (22.3, 18)], "strobes": [(12.24, 13)],
        "_sfx": [{"t": 11.22, "tipo": "riser", "dur": 1.46}, {"t": 6.94, "tipo": "whoosh"}, {"t": 16.28, "tipo": "whoosh"}]}


def fix_trips(cuts):
    """Las tres tomas de un tríptico comparten intervalo: les doy la duración del bloque completo."""
    out = []
    for j, c in enumerate(cuts):
        out.append(c)
    return out


if __name__ == "__main__":
    build("A", A, TXT_A, EX_A)
    # tríptico: las 3 tomas duran el bloque; el builder calcula la duración con el siguiente corte "real"
    Bc = []
    for c in B: Bc.append(c)
    build("B", Bc, TXT_B, EX_B)
