"""Video 2 de Yahir ("Lo que más me frenó al empezar"): memes (stickers) y efectos a mano anclados a palabras.
Uso: python3 memes_v2.py words.json sfx_extra.json            -> efectos a mano (para aplicar.py --sfx-extra)
     python3 memes_v2.py words.json --props props.json         -> agrega los stickers a props.json
"""
import json, re, sys

W = json.load(open(sys.argv[1]))
def b(s): return re.sub(r"[^\wáéíóúñ]", "", s.lower())
def t(word, n=1, after=0.0, end=False):
    c = 0
    for w in W:
        if w[0] >= after and b(w[2]) == word:
            c += 1
            if c == n: return w[1] if end else w[0]
    raise SystemExit(f"no encuentro {word}")

T = dict(esto=t("esto", end=True), pensaba=t("pensaba"), pocos=t("pocos"), quedado=t("quedado", end=True), precios=t("precios"),
         func=t("funcionan"), y=t("y", after=t("funcionan")), asi=t("así"), empieza=t("empieza"), mej=t("mejorando"),
         poco=t("poco", after=t("poquito"), end=True), empezar=t("empezar", after=t("sino")), esperando=t("esperando"), frenó=t("frenó"))
M = "yahir/memes/"
if "--props" in sys.argv:
    pp = sys.argv[sys.argv.index("--props") + 1]; P = json.load(open(pp)); end = P["duration"]
    P["stickers"] = [
        {"t0": T["pocos"] - 0.05, "t1": T["quedado"] + 0.3, "src": M + "estantes_vacios.jpg", "x": 0.5, "y": 0.80, "w": 620, "rot": -3},
        {"t0": T["precios"] - 0.08, "t1": T["func"] - 0.02, "src": M + "cuanto_vale.jpg", "x": 0.5, "y": 0.80, "w": 520, "rot": 3},
        {"t0": T["func"] - 0.02, "t1": T["y"] - 0.02, "src": M + "stonks.jpg", "x": 0.5, "y": 0.80, "w": 600, "rot": -2},
        {"t0": T["y"] - 0.02, "t1": T["asi"] - 0.05, "src": M + "not_stonks.jpg", "x": 0.5, "y": 0.76, "w": 360, "rot": 2},
        {"t0": T["mej"] - 0.05, "t1": T["poco"] + 0.45, "src": M + "stonks.jpg", "x": 0.5, "y": 0.80, "w": 600, "rot": 2},
        {"t0": T["esperando"] - 0.05, "t1": end, "src": M + "esperando.jpg", "x": 0.5, "y": 0.80, "w": 640, "rot": -2},
    ]
    json.dump(P, open(pp, "w"), ensure_ascii=False); print(len(P["stickers"]), "stickers")
else:
    X = [{"t": T["frenó"], "archivo": "whoosh_4", "db": -16, "alinear": "pico"},          # gancho: sube hasta "frenó"
         {"t": T["esto"] + 0.02, "archivo": "freno_1", "db": -13, "alinear": "inicio"},  # "…fue esto." -> scratch de disco
         {"t": T["pensaba"], "archivo": "boing_1", "db": -12, "alinear": "inicio"},      # "Yo pensaba que…" (ingenuo)
         {"t": T["pocos"] - 0.05, "archivo": "triste_2", "db": -13, "alinear": "inicio"},
         {"t": T["precios"] - 0.08, "archivo": "kaching_1", "db": -12, "alinear": "inicio"},
         {"t": T["func"] - 0.02, "archivo": "boom_1", "db": -14, "alinear": "pico"},
         {"t": T["y"] - 0.02, "archivo": "triste_1", "db": -14, "alinear": "inicio"},
         {"t": T["empieza"], "archivo": "ding_1", "db": -14, "alinear": "inicio"},
         {"t": T["mej"] - 0.05, "archivo": "boom_1", "db": -14, "alinear": "pico"},
         {"t": T["empezar"], "archivo": "tada_1", "db": -10, "alinear": "inicio"},
         {"t": T["esperando"] - 0.05, "archivo": "grillos_1", "db": -12, "alinear": "inicio"}]
    json.dump(X, open(sys.argv[2], "w"), indent=1); print(len(X), "efectos a mano")
