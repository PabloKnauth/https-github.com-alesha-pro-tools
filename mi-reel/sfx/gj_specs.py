"""Especificación de los videos de Grupo Joyero: alinea el texto del GUION con los tiempos de Whisper y ancla cada widget a una palabra.
Uso: python3 gj_specs.py <carpeta_trabajo> v1|v2   (usa a1/a2.words.json) -> props_<v>.json, events_<v>.json"""
import json, re, sys, unicodedata, difflib
D, V = sys.argv[1:3]
N = {"v1": "a1", "v2": "a2"}[V]
SCRIPT = {
 "v1": "¿Dónde puedes encontrar más de 400 modelos de joyería de plata a precios de mayoreo? En la tienda en línea de Grupo Joyero encontrarás anillos, aretes, cadenas, pulseras, dijes y una excelente variedad de diseños para surtir tu negocio. Adquiere joyería de plata .925 directamente desde Taxco, Guerrero, con envíos a todo México. Visita grupojoyero.mx, selecciona tus modelos favoritos y realiza tu pedido.",
 "v2": "¿Buscas nuevos diseños de joyería para sorprender a tus clientes? Descubre las colecciones de Grupo Joyero, donde encontrarás desde piezas clásicas y elegantes hasta diseños modernos para diferentes gustos y estilos. Renueva tu catálogo con joyería de plata .925 a precios de mayoreo, sin necesidad de salir de casa. Ingresa a grupojoyero.mx y descubre todas las opciones que tenemos para tu negocio.",
}[V]
def nb(w): return re.sub(r"[^\w.]", "", unicodedata.normalize("NFD", w.lower())).replace("́", "")
def nb2(w): return "".join(c for c in unicodedata.normalize("NFD", w.lower()) if unicodedata.category(c) != "Mn").strip(".,?¿!;:")
W = json.load(open(f"{D}/{N}.words.json"))
S = SCRIPT.split()
wn, sn = [nb2(w[2]) for w in W], [nb2(s) for s in S]
sm = difflib.SequenceMatcher(None, sn, wn, autojunk=False)
T = [None] * len(S)
for op, i1, i2, j1, j2 in sm.get_opcodes():
    if op == "equal":
        for k in range(i2 - i1): T[i1 + k] = (W[j1 + k][0], W[j1 + k][1])
    elif i2 > i1:
        if j2 > j1: a, b = W[j1][0], W[j2 - 1][1]
        else:
            a = W[j1 - 1][1] if j1 > 0 else 0.0; b = W[j1][0] if j1 < len(W) else a + 0.3 * (i2 - i1)
            if b <= a: b = a + 0.25 * (i2 - i1)
        st = (b - a) / (i2 - i1)
        for k in range(i2 - i1): T[i1 + k] = (round(a + k * st, 2), round(a + (k + 1) * st, 2))
words = [[round(T[i][0], 2), round(T[i][1], 2), S[i]] for i in range(len(S))]
for i in range(len(words) - 1):                     # sin solapes
    if words[i][1] > words[i + 1][0]: words[i][1] = words[i + 1][0]
# correcciones de tiempos medidas sobre la energía del audio (Whisper se desfasa en pausas largas)
def fix(w, a, b):
    for x in words:
        if x[2] == w: x[0], x[1] = a, b
if V == "v2":
    for w, a, b in [("sorprender", 4.5, 5.5), ("a", 5.5, 5.7), ("tus", 5.7, 6.0), ("clientes?", 6.0, 7.0)]:
        k = [i for i, x in enumerate(words) if x[2] == w and 4.0 < x[0] < 7.5]
        for i in k: words[i][0], words[i][1] = a, b
if V == "v1": fix("grupojoyero.mx,", 19.65, 21.1)
def at(w, n=1, after=0.0):
    k = 0
    for s, e, x in words:
        if s >= after and nb2(x) == nb2(w):
            k += 1
            if k == n: return s
    raise SystemExit(f"no encontrada: {w} #{n}")
def end(w, n=1, after=0.0):
    s = at(w, n, after); return next(e for a, e, x in words if a == s)
AUD = max(w[1] for w in W) + 0.4
TAIL = 1.3
DUR = round(max(AUD, words[-1][1] + 0.35) + TAIL, 2)
CATS = [("Anillos", "129 modelos", "gj/prod/anillos.jpg", "anillos"), ("Aretes", "163 modelos", "gj/prod/aretes.jpg", "aretes"),
        ("Cadenas", "53 modelos", "gj/prod/cadenas.jpg", "cadenas"), ("Pulseras", "67 modelos", "gj/prod/pulseras.jpg", "pulseras"), ("Dijes", "18 modelos", "gj/prod/dijes.jpg", "dijes")]
cards = []; cuts = []; hl = []
if V == "v1":
    cuts = [0, 1.4, 3.8, 6.5, 7.0, 7.5, 8.0, 8.6, 9.4, 11.7, 14.0, 18.4]
    cards += [{"type": "stat", "at": at("400") - 0.15, "until": end("mayoreo") + 0.1, "label": "MÁS DE", "value": "+400", "sub": "modelos de joyería de plata", "y": 250}]
    cards += [{"type": "phone", "at": at("tienda") - 0.1, "until": end("Joyero") + 0.55, "from": 0.0, "to": 0.12}]
    cards += [{"type": "cats", "at": at("anillos") - 0.15, "until": end("dijes") + 1.6, "title": "EN LA TIENDA", "y": 230,
               "items": [[at(k), n, d, img] for n, d, img, k in CATS]}]
    cards += [{"type": "badge", "at": at("plata", 2) - 0.05, "until": end(".925") + 0.5, "big": ".925", "small": "PLATA", "y": 330}]
    cards += [{"type": "map", "at": at("directamente") - 0.05, "until": end("Guerrero,") + 0.15, "title": "Taxco, Guerrero", "sub": "DIRECTO DESDE", "mode": "taxco"}]
    cards += [{"type": "map", "at": at("envíos") - 0.1, "until": end("México.") + 0.45, "title": "Envíos a todo México", "sub": "DESDE TAXCO", "mode": "mexico"}]
    cards += [{"type": "url", "at": at("Visita") - 0.05, "until": at("selecciona") - 0.1, "text": "grupojoyero.mx", "y": 1100}]
    cards += [{"type": "phone", "at": at("selecciona") - 0.1, "until": end("pedido.") + 0.25, "from": 0.34, "to": 0.62}]
    hl = ["400", "mayoreo", "anillos,", "aretes,", "cadenas,", "pulseras,", "dijes", ".925", "Taxco,", "México.", "grupojoyero.mx,", "pedido."]
    outro = {"at": round(end("pedido.") + 0.35, 2), "line": "grupojoyero.mx", "sub": "JOYERÍA DE PLATA .925 · TAXCO, GUERRERO"}
    shots_t = [0, 1.4, 3.8, 6.5, 7.0, 7.5, 8.0, 8.6, 9.4, 11.7, 14.0, 18.4]
    intro = None
else:
    cuts = [0, 3.0, 7.3, 9.6, 11.0, 13.8, 17.1, 19.0]
    cards += [{"type": "chips", "at": at("nuevos") - 0.1, "until": end("clientes?") + 0.15, "title": "NUEVOS DISEÑOS", "y": 300,
               "items": [[at("nuevos"), "Nuevos diseños"], [at("sorprender"), "Para sorprender"], [at("clientes?") - 0.05, "A tus clientes"]]}]
    cards += [{"type": "strip", "at": at("Descubre") - 0.1, "until": end("Joyero,") + 0.7, "y": 420,
               "items": [[n, img] for n, d, img, k in CATS] + [["Juegos", "gj/prod/juegos.jpg"]]}]
    cards += [{"type": "chips", "at": at("clásicas") - 0.15, "until": end("estilos.") + 0.1, "title": "PARA TODOS LOS GUSTOS", "y": 300,
               "items": [[at("clásicas"), "Clásicas"], [at("elegantes"), "Elegantes"], [at("modernos"), "Modernas"]]}]
    cards += [{"type": "badge", "at": at("plata") - 0.05, "until": end(".925") + 0.5, "big": ".925", "small": "PLATA", "y": 330}]
    cards += [{"type": "chips", "at": at("precios") - 0.1, "until": end("mayoreo,") + 0.15, "y": 420, "items": [[at("precios"), "Precios de mayoreo"]]}]
    cards += [{"type": "chips", "at": at("necesidad") - 0.1, "until": end("casa.") + 0.2, "y": 420, "items": [[at("necesidad"), "Sin salir de casa"]]}]
    cards += [{"type": "url", "at": at("Ingresa") - 0.05, "until": end("negocio.") + 0.3, "text": "grupojoyero.mx", "y": 1100}]
    hl = ["nuevos", "diseños", "colecciones", "clásicas", "elegantes", "modernos", ".925", "mayoreo,", "casa.", "grupojoyero.mx"]
    outro = {"at": round(end("negocio.") + 0.55, 2), "line": "grupojoyero.mx", "sub": "JOYERÍA DE PLATA .925 · TAXCO, GUERRERO"}
    shots_t = [0, 3.0, 7.3, 9.6, 11.0, 13.8, 17.1, 19.0]
    intro = {"until": 1.3}
nshots = len(shots_t)
shots = [{"src": f"gj/shots/{V}_{i}.mp4", "at": shots_t[i], "until": (shots_t[i + 1] if i + 1 < nshots else DUR)} for i in range(nshots)]
props = {"duration": DUR, "shots": shots, "words": words, "highlight": hl, "cards": cards, "outro": outro}
if intro: props["intro"] = intro
json.dump(props, open(f"{D}/props_{V}.json", "w"), ensure_ascii=False)
ev = {"duration": DUR, "whoosh": [t for t in shots_t[1:]], "pop": [c2[0] for c in cards if c["type"] in ("cats", "chips") for c2 in c["items"]],
      "hit": [c["at"] + 0.05 for c in cards if c["type"] in ("badge", "stat")], "type": [[c["at"] + 0.15, c["at"] + 1.2] for c in cards if c["type"] == "url"],
      "riser": [], "music": False, "sfx_db": -22}
json.dump(ev, open(f"{D}/events_{V}.json", "w"))
print(V, "duración", DUR, "| palabras", len(words), "| sin alinear con Whisper:", sum(1 for o in sm.get_opcodes() if o[0] != "equal"), "bloques")
print(" ".join(f"{w[0]:.1f}:{w[2]}" for w in words))
