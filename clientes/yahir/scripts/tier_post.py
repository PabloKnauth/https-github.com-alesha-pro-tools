"""Tier list de Yahir ("gorras para regalar", dic 2026): tabla S/A/B/C, memes y efectos anclados a palabras.
Uso: python3 tier_post.py words.json sfx_extra.json      -> efectos a mano (para aplicar.py --sfx-extra)
     python3 tier_post.py words.json --props props.json  -> agrega la tabla (props.tier) y los memes (props.stickers)
Whisper oye las letras como "esa / ala / vez / serie" (S / A / B / C): se buscan por esas formas.
"""
import json, re, sys, unicodedata

W = json.load(open(sys.argv[1]))
def b(s):
    s = unicodedata.normalize("NFD", s.lower()); s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9ñ]", "", s)
def t(formas, after=0.0, end=False):
    for w in W:
        if w[0] >= after - 1e-6 and b(w[2]) in formas: return w[1] if end else w[0]
    raise SystemExit(f"no encuentro {formas} después de {after}")

S = t({"s", "esa", "ese", "es"}); A = t({"a", "ala", "la"}, after=t({"todo"}, after=S, end=True))
B = t({"b", "vez", "be", "ve"}, after=t({"ajusta"}, after=A, end=True)); C = t({"c", "serie", "se", "ce"}, after=t({"talla"}, after=B, end=True))
todo = t({"todo"}, after=S, end=True); fuertes = t({"fuertes"}, after=C); estilo = t({"estilo"}, after=C, end=True)
consejo = t({"consejo"}, after=C); segura = t({"segura"}, after=consejo); ajustable = t({"ajustable", "costable"}, after=segura, end=True)
outfit = t({"outfit"}, after=ajustable); regalo = t({"regalo"}, after=outfit); checa = t({"checa"}, after=regalo)
fin = W[-1][1]
I = "yahir/tier/"; M = "yahir/memes/"

if "--props" in sys.argv:
    pp = sys.argv[sys.argv.index("--props") + 1]; P = json.load(open(pp)); end = P["duration"]
    P["tier"] = {"t0": 0.0, "t1": end - 0.35, "x": 18, "y": 760, "w": 300, "titulo": "TIER LIST", "sub": "gorras para regalar",
                 "filas": [{"letra": "S", "color": "#FFC83D", "t": S, "label": "Curva ajustable", "img": I + "curva.jpg"},
                           {"letra": "A", "color": "#FF6B5B", "t": A, "label": "Trucker de malla", "img": I + "trucker.jpg"},
                           {"letra": "B", "color": "#5BE3B0", "t": B, "label": "Plana cerrada", "img": I + "plana.jpg"},
                           {"letra": "C", "color": "#B9B9C3", "t": C, "label": "Diseños llamativos", "img": I + "disenos.jpg"}],
                 "focos": [{"t": segura - 0.1, "t1": outfit, "letra": "S"}]}
    P["stickers"] = [
        {"t0": todo - 0.35, "t1": A - 0.05, "src": M + "stonks.jpg", "x": 0.64, "y": 0.80, "w": 500, "rot": -2},
        {"t0": fuertes - 0.05, "t1": estilo + 0.4, "src": M + "not_stonks.jpg", "x": 0.64, "y": 0.78, "w": 340, "rot": 2},
    ]
    json.dump(P, open(pp, "w"), ensure_ascii=False); print("tabla +", len(P["stickers"]), "memes")
else:
    X = [{"t": 0.02, "archivo": "whoosh_4", "db": -16, "alinear": "inicio"}]                      # entra la tabla
    X += [{"t": x, "archivo": "pop_2", "db": -12, "alinear": "inicio"} for x in (S, A, B, C)]       # se llena cada fila
    X += [{"t": todo - 0.35, "archivo": "boom_1", "db": -14, "alinear": "pico"},                   # stonks
          {"t": fuertes - 0.05, "archivo": "triste_1", "db": -14, "alinear": "inicio"},            # not stonks
          {"t": consejo, "archivo": "ding_1", "db": -14, "alinear": "inicio"},
          {"t": regalo, "archivo": "kaching_1", "db": -13, "alinear": "inicio"},
          {"t": checa, "archivo": "tada_1", "db": -11, "alinear": "inicio"}]
    json.dump(X, open(sys.argv[2], "w"), indent=1); print(len(X), "efectos a mano")
