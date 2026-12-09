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
todo = t({"todo"}, after=t({"combina"}, after=S), end=True); fuertes = t({"fuertes"}, after=C); estilo = t({"estilo"}, after=C, end=True)
consejo = t({"consejo"}, after=C); segura = t({"segura"}, after=consejo); ajustable = t({"ajustable", "costable"}, after=segura, end=True)
outfit = t({"outfit"}, after=ajustable); regalo = t({"regalo"}, after=outfit); checa = t({"checa"}, after=regalo)
fin = W[-1][1]
def nxt(x): return next(w[0] for w in W if w[0] > x + 0.01)  # inicio de la palabra siguiente (fin de la pausa de meme)
juvenil = t({"juvenil", "cubenil", "jubenil"}, after=A); talla_b = t({"talla"}, after=B, end=True)
# v4: pausas de meme (tramos mudos en el spec) tras "todo.", "talla." (B) y "estilo."
pz_todo = (todo + 0.03, nxt(todo) - 0.04); pz_talla = (talla_b + 0.03, nxt(talla_b) - 0.04); pz_estilo = (estilo + 0.03, nxt(estilo) - 0.04)
I = "yahir/tier/"; M = "yahir/memes/"

if "--props" in sys.argv:
    pp = sys.argv[sys.argv.index("--props") + 1]; P = json.load(open(pp)); end = P["duration"]
    # tabla compacta a la derecha (la persona ocupa ~0,20–0,78 del ancho a la altura del pecho; con w 370 la tapaba)
    P["tier"] = {"t0": max(0.0, S - 0.45), "t1": end - 0.35, "x": 1080 - 196 - 12, "y": 640, "w": 196, "titulo": "TIER LIST",
                 "compacto": True,
                 "filas": [{"letra": "S", "color": "#FFC83D", "t": S, "label": "Curva ajustable", "img": I + "curva.jpg"},
                           {"letra": "A", "color": "#FF6B5B", "t": A, "label": "Trucker de malla", "img": I + "trucker.jpg"},
                           {"letra": "B", "color": "#5BE3B0", "t": B, "label": "Plana cerrada", "img": I + "plana.jpg"},
                           {"letra": "C", "color": "#B9B9C3", "t": C, "label": "Diseños llamativos", "img": I + "disenos.jpg"}],
                 "focos": [{"t": segura - 0.1, "t1": outfit, "letra": "S"}]}
    # gancho en pantalla sobre la toma muda del inicio (no hay toma con la frase dicha): el porqué de la tier list
    if W[0][0] > 1.5:
        h = W[0][0] - 0.06; m = (S - 0.05) * 0.45  # m = el pop de "te hago la tier list"  # el gancho termina justo en la primera palabra ("En S…")
        def w(tx, a, b, key=False, alt=False):
            d = {"t0": a, "t1": b, "text": tx}
            if key: d["key"] = True
            if alt: d["alt"] = True
            return d
        P["pages"] = [{"t0": 0.0, "t1": m, "lines": [[w("¿No sabes qué gorra", 0.0, m)], [w("regalar?", 0.25, m, key=True)]], "y": 0.15, "ks": 2.6},
                      {"t0": m, "t1": h, "lines": [[w("Te hago la", m, h)], [w("tier list", m + 0.2, h, key=True)],
                                                     [w("para que sí le atines", m + 0.45, h, alt=True)]], "y": 0.15, "ks": 2.6}] + \
                     [q for q in P["pages"] if q["t0"] >= h - 0.01]
    P["stickers"] = [
        # pausas de meme: grandes al centro
        {"t0": pz_todo[0], "t1": pz_todo[1], "src": M + "stonks.jpg", "x": 0.47, "y": 0.62, "w": 820, "rot": -2},
        {"t0": pz_talla[0], "t1": pz_talla[1], "src": "yahir/img/apretada1.jpg", "x": 0.28, "y": 0.62, "w": 460, "rot": -4, "borde": "#FF6B5B"},
        {"t0": pz_talla[0] + 0.12, "t1": pz_talla[1], "src": "yahir/img/flotando1.jpg", "x": 0.70, "y": 0.66, "w": 460, "rot": 4, "borde": "#FF6B5B"},
        {"t0": pz_estilo[0], "t1": pz_estilo[1], "src": M + "not_stonks.jpg", "x": 0.47, "y": 0.60, "w": 600, "rot": 2},
        # sobre la voz: abajo sin tocar la cara
        {"t0": juvenil - 0.1, "t1": B - 0.1 if B - juvenil < 2.2 else juvenil + 1.8, "src": M + "abuelo_juvenil.jpg", "x": 0.40, "y": 0.80, "w": 420, "rot": -3},
        {"t0": consejo - 0.1, "t1": min(segura - 0.1, consejo + 1.8), "src": M + "sabio.jpg", "x": 0.40, "y": 0.80, "w": 400, "rot": 3},
    ]
    json.dump(P, open(pp, "w"), ensure_ascii=False); print("tabla +", len(P["stickers"]), "memes")
else:
    X = [{"t": 0.02, "archivo": "whoosh_4", "db": -16, "alinear": "inicio"}]                      # gancho
    if W[0][0] > 1.5: X.append({"t": (S - 0.05) * 0.45, "archivo": "pop_1", "db": -12, "alinear": "inicio"})      # "te hago la tier list"
    X.append({"t": max(0.0, S - 0.45), "archivo": "whoosh_2", "db": -17, "alinear": "inicio"})      # entra la tabla
    X += [{"t": x, "archivo": "pop_2", "db": -12, "alinear": "inicio"} for x in (S, A, B, C)]       # se llena cada fila
    X += [{"t": pz_todo[0], "archivo": "boom_1", "db": -13, "alinear": "pico"},                   # stonks
          {"t": pz_talla[0], "archivo": "boing_1", "db": -12, "alinear": "inicio"},                # apretada / flotando
          {"t": pz_estilo[0], "archivo": "triste_1", "db": -13, "alinear": "inicio"},              # not stonks
          {"t": juvenil - 0.1, "archivo": "pop_1", "db": -13, "alinear": "inicio"},                # abuelo juvenil
          {"t": consejo - 0.1, "archivo": "ding_1", "db": -13, "alinear": "inicio"},                # sabio
          {"t": regalo, "archivo": "kaching_1", "db": -13, "alinear": "inicio"},
          {"t": checa, "archivo": "tada_1", "db": -11, "alinear": "inicio"}]
    json.dump(X, open(sys.argv[2], "w"), indent=1); print(len(X), "efectos a mano")
