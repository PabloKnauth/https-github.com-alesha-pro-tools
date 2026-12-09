"""Anuncio pautado de Yahir Shop, Navidad 2026 (tomas IMG_9652–9663): producto en pantalla desde el segundo 2, objeciones
(talla, presupuesto) respondidas con tarjetas, y llamada a la acción con lugar, envío y fecha límite. Todo anclado a palabras.
Uso: python3 anuncio_post.py words.json sfx_extra.json      -> efectos a mano (para aplicar.py --sfx-extra)
     python3 anuncio_post.py words.json --props props.json  -> fotos de producto (props.stickers) y tarjetas (props.ctas)
Zona segura de Meta (Reels/Stories): nada importante arriba del 14 % ni debajo del ~80 %; tarjetas entre y 0,54 y 0,78.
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

nav1 = t({"navidad"}); use = t({"use", "uce", "usen", "uso"}, after=nav1); gorra = t({"gorra"}, after=use)
falla = t({"falla", "faya"}, after=gorra, end=True); estilos = t({"estilos"}, after=falla)
curvas = t({"curvas", "curva"}, after=estilos); trucker = t({"trucker", "troquer", "traker", "trocker", "truker"}, after=curvas)
planas = t({"planas", "plana"}, after=trucker); planas_f = t({"planas", "plana"}, after=trucker, end=True)
marcada = t({"marcada", "marcadas"}, after=planas); presu = t({"presupuesto"}, after=marcada, end=True)
talla = t({"talla"}, after=presu); ajust = t({"ajustable", "ajustables", "justable"}, after=talla)
foto = t({"foto"}, after=ajust); escog = t({"escogerla", "cogerla", "escogerlas"}, after=foto, end=True)
aparta = t({"apartamos", "apartamo"}, after=escog); regalar2 = t({"regalar"}, after=aparta, end=True)
malin = t({"malinalco", "malinaco", "marinalco", "malinalko"}, after=regalar2); mandamos = t({"mandamos"}, after=malin)
pide = t({"pide", "pida"}, after=mandamos); dic = t({"diciembre"}, after=pide, end=True)
mandanos = t({"mandanos", "mandame", "mandenos", "mandome", "manda", "mandeme"}, after=dic); hoy = t({"hoy"}, after=mandanos, end=True)
nav2 = t({"navidad"}, after=hoy); corone = t({"corone", "corona", "coronen"}, after=nav2)
fin = W[-1][1]
ORO, CORAL, MENTA = "#FFC83D", "#FF6B5B", "#5BE3B0"
I = "yahir/tier/"; G = "yahir/img/"

if "--props" in sys.argv:
    pp = sys.argv[sys.argv.index("--props") + 1]; P = json.load(open(pp)); end = P["duration"]
    P["stickers"] = [
        # producto desde el segundo ~2: "algo que sí se use" -> gorras de la tienda a los lados (sin tocar la cara)
        {"t0": use - 0.15, "t1": falla + 0.1, "src": G + "nuestra1.jpg", "x": 0.80, "y": 0.66, "w": 330, "rot": 5},
        {"t0": gorra - 0.05, "t1": falla + 0.1, "src": G + "nuestra2.jpg", "x": 0.20, "y": 0.70, "w": 330, "rot": -5},
        # "curvas, trucker y planas": una por estilo, en fila
        {"t0": curvas - 0.05, "t1": planas_f + 0.55, "src": I + "curva.jpg", "x": 0.20, "y": 0.70, "w": 300, "rot": -5, "borde": ORO},
        {"t0": trucker - 0.05, "t1": planas_f + 0.55, "src": I + "trucker.jpg", "x": 0.50, "y": 0.74, "w": 300, "rot": 2, "borde": CORAL},
        {"t0": planas - 0.05, "t1": planas_f + 0.55, "src": I + "plana.jpg", "x": 0.80, "y": 0.70, "w": 300, "rot": 5, "borde": MENTA},
    ]
    P["ctas"] = [
        {"t0": marcada - 0.1, "t1": presu + 0.25, "x": 0.5, "y": 0.62, "w": 640, "icono": "estrella", "titulo": "Cada calidad marcada",
         "sub": "Tú eliges según tu presupuesto", "color": ORO},
        {"t0": talla - 0.15, "t1": foto - 0.1, "x": 0.5, "y": 0.62, "w": 620, "icono": "talla", "titulo": "¿No sabes su talla?",
         "sub": "Llévate una ajustable", "color": CORAL},
        {"t0": foto - 0.1, "t1": escog + 0.2, "x": 0.5, "y": 0.62, "w": 640, "icono": "chat", "titulo": "Mándame foto de su estilo",
         "sub": "Y te ayudo a escogerla", "color": MENTA},
        {"t0": aparta - 0.1, "t1": regalar2 + 0.2, "x": 0.5, "y": 0.62, "w": 640, "icono": "regalo", "titulo": "Apártala por WhatsApp",
         "sub": "Te la entregamos lista para regalar", "color": MENTA},
        # lugar, envío y fecha se apilan y se quedan hasta el "aparta su regalo hoy"
        {"t0": malin - 0.1, "t1": hoy + 0.1, "x": 0.5, "y": 0.555, "w": 600, "icono": "pin", "titulo": "Tienda en Malinalco",
         "color": CORAL, "desde": "izq"},
        {"t0": mandamos - 0.05, "t1": hoy + 0.1, "x": 0.5, "y": 0.635, "w": 600, "icono": "envio", "titulo": "Envíos a todo México",
         "color": MENTA, "desde": "der"},
        {"t0": pide - 0.05, "t1": hoy + 0.1, "x": 0.5, "y": 0.715, "w": 600, "icono": "fecha", "titulo": "Pide antes del 24 dic",
         "color": ORO, "desde": "izq"},
        {"t0": mandanos - 0.1, "t1": hoy + 0.1, "x": 0.5, "y": 0.475, "w": 600, "icono": "chat", "titulo": "Mándanos mensaje",
         "sub": "Aparta su regalo hoy", "color": ORO, "desde": "abajo"},
        # cierre: marca + la frase de la campaña
        {"t0": corone - 0.1, "t1": end - 0.05, "x": 0.5, "y": 0.62, "w": 600, "icono": "corona", "titulo": "Yahir Shop",
         "sub": "Esta Navidad, que se corone", "color": ORO},
    ]
    json.dump(P, open(pp, "w"), ensure_ascii=False); print(len(P["stickers"]), "fotos +", len(P["ctas"]), "tarjetas")
else:
    X = [{"t": 0.02, "archivo": "whoosh_4", "db": -16, "alinear": "inicio"},
         {"t": nav1 - 0.05, "archivo": "cascabeles_1", "db": -19, "alinear": "inicio"},
         {"t": use - 0.15, "archivo": "pop_1", "db": -13, "alinear": "inicio"},
         {"t": gorra - 0.05, "archivo": "pop_2", "db": -12, "alinear": "inicio"}]
    X += [{"t": x - 0.05, "archivo": "pop_2", "db": -12, "alinear": "inicio"} for x in (curvas, trucker, planas)]
    X += [{"t": marcada - 0.1, "archivo": "whoosh_1", "db": -18, "alinear": "inicio"},
          {"t": presu - 0.3, "archivo": "kaching_1", "db": -14, "alinear": "inicio"},
          {"t": talla - 0.15, "archivo": "pop_1", "db": -13, "alinear": "inicio"},
          {"t": foto - 0.1, "archivo": "pop_2", "db": -12, "alinear": "inicio"},
          {"t": aparta - 0.1, "archivo": "ding_1", "db": -15, "alinear": "inicio"},
          {"t": malin - 0.1, "archivo": "whoosh_3", "db": -17, "alinear": "inicio"},
          {"t": mandamos - 0.05, "archivo": "whoosh_1", "db": -17, "alinear": "inicio"},
          {"t": pide - 0.05, "archivo": "pop_1", "db": -12, "alinear": "inicio"},
          {"t": mandanos - 0.1, "archivo": "ding_1", "db": -14, "alinear": "inicio"},
          {"t": nav2 - 0.05, "archivo": "cascabeles_2", "db": -20, "alinear": "inicio"},
          {"t": corone - 0.05, "archivo": "tada_1", "db": -12, "alinear": "inicio"}]
    json.dump(X, open(sys.argv[2], "w"), indent=1); print(len(X), "efectos a mano")
