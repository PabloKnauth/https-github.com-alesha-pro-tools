"""Especificación de los videos de Grupo Joyero (1..5): alinea el texto del GUION con los tiempos de Whisper (sobre la voz ya limpia)
y ancla cada widget y cada corte de toma a una palabra.   Uso: python3 gj_specs.py <dir> <1..5>
Lee <dir>/c<N>.words.json y gj_scripts.py; escribe props_v<N>.json, events_v<N>.json y shots_v<N>.json (para gj_shots.py)."""
import json, re, subprocess, sys, unicodedata, difflib, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gj_scripts import SCRIPTS
D, NUM = sys.argv[1], sys.argv[2]; V = f"v{NUM}"; A = f"a{NUM}"
CLIPS = f"{D}/clips"
def nb2(w): return "".join(c for c in unicodedata.normalize("NFD", w.lower()) if unicodedata.category(c) != "Mn").strip(".,?¿!;:")
W = json.load(open(f"{D}/c{NUM}.words.json")); S = SCRIPTS[A].split()
sm = difflib.SequenceMatcher(None, [nb2(s) for s in S], [nb2(w[2]) for w in W], autojunk=False)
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
for i in range(len(words) - 1):
    if words[i][1] > words[i + 1][0]: words[i][1] = words[i + 1][0]
def at(w, n=1, after=0.0):
    k = 0
    for s, e, x in words:
        if s >= after and nb2(x) == nb2(w):
            k += 1
            if k == n: return s
    raise SystemExit(f"no encontrada: {w} #{n}")
def end(w, n=1, after=0.0):
    s = at(w, n, after); return next(e for a, e, x in words if a == s)
CATS = [("Anillos", "129 modelos", "gj/prod/anillos.jpg", "anillos"), ("Aretes", "163 modelos", "gj/prod/aretes.jpg", "aretes"),
        ("Cadenas", "53 modelos", "gj/prod/cadenas.jpg", "cadenas"), ("Pulseras", "67 modelos", "gj/prod/pulseras.jpg", "pulseras"), ("Dijes", "18 modelos", "gj/prod/dijes.jpg", "dijes")]
URLC = lambda a, b, y=1100: {"type": "url", "at": a, "until": b, "text": "grupojoyero.mx", "y": y}
cards, hl, intro = [], [], None
# cada toma: (ancla de inicio | None, clip, inicio en el clip, foco x)
if V == "v1":
    first = words[0][0]
    shots = [(None, "IMG_9439.MOV", 0.4, .5), (("más", 1, 0.0), "IMG_9058.MOV", 1.0, .5), (("mayoreo?", 1, 0.0), "IMG_8695.MOV", 0.5, .45), (("anillos,", 1, -0.1), "IMG_9393.MOV", 1.0, .5),
             (("aretes,", 1, -0.1), "IMG_9126.MOV", 1.0, .45), (("cadenas,", 1, -0.1), "IMG_9441.MOV", 0.2, .5), (("pulseras,", 1, -0.1), "IMG_9389.MOV", 0.0, .5),
             (("dijes", 1, -0.1), "IMG_0454.MOV", 2.0, .5), (("variedad", 1, 0.0), "IMG_8696.MOV", 6.0, .45), (("Adquiere", 1, -0.1), "IMG_9445.MOV", 0.5, .5),
             (("directamente", 1, -0.1), "IMG_9406.MOV", 5.0, .5), (("Visita", 1, 0.0), "IMG_9128.MOV", 1.0, .5)]
    cards = [{"type": "stat", "at": at("400") - 0.15, "until": end("mayoreo?") + 0.1, "label": "MÁS DE", "value": "+400", "sub": "modelos de joyería de plata", "y": 250},
             {"type": "phone", "at": at("tienda") - 0.1, "until": end("Joyero") + 0.55, "from": 0.0, "to": 0.12},
             {"type": "cats", "at": at("anillos,") - 0.15, "until": end("dijes") + 1.6, "title": "EN LA TIENDA", "y": 230, "items": [[at(k + ("," if k != "dijes" else "")), n, d, img] for n, d, img, k in CATS]},
             {"type": "badge", "at": at("plata", 2) - 0.05, "until": end(".925") + 0.5, "big": ".925", "small": "PLATA", "y": 330},
             {"type": "map", "at": at("directamente") - 0.05, "until": end("Guerrero,") + 0.15, "title": "Taxco, Guerrero", "sub": "DIRECTO DESDE", "mode": "taxco"},
             {"type": "map", "at": at("envíos") - 0.1, "until": end("México.") + 0.45, "title": "Envíos a todo México", "sub": "DESDE TAXCO", "mode": "mexico"},
             URLC(at("Visita") - 0.05, at("selecciona") - 0.1),
             {"type": "phone", "at": at("selecciona") - 0.1, "until": end("pedido.") + 0.25, "from": 0.34, "to": 0.62}]
    hl = ["400", "mayoreo?", "anillos,", "aretes,", "cadenas,", "pulseras,", "dijes", ".925", "Taxco,", "México.", "grupojoyero.mx,", "pedido."]; last = "pedido."
elif V == "v2":
    shots = [(None, "IMG_9058.MOV", 6.0, .5), (("para", 1, 0.3), "IMG_0454.MOV", 8.0, .5), (("Descubre", 1, 0.0), "IMG_8696.MOV", 1.0, .45), (("desde", 1, 0.0), "IMG_9439.MOV", 0.0, .5),
             (("hasta", 1, 0.0), "IMG_8695.MOV", 4.5, .45), (("Renueva", 1, 0.0), "IMG_9445.MOV", 1.5, .5), (("sin", 1, 0.0), "IMG_9126.MOV", 3.0, .45), (("Ingresa", 1, 0.0), "IMG_9128.MOV", 2.0, .5)]
    intro = {"until": max(0.9, words[0][0] - 0.05)}
    cards = [{"type": "chips", "at": at("nuevos") - 0.1, "until": end("clientes?") + 0.15, "title": "NUEVOS DISEÑOS", "y": 300, "items": [[at("nuevos"), "Nuevos diseños"], [at("sorprender"), "Para sorprender"], [at("clientes?") - 0.05, "A tus clientes"]]},
             {"type": "strip", "at": at("Descubre") - 0.1, "until": end("Joyero,") + 0.7, "y": 420, "items": [[n, img] for n, d, img, k in CATS] + [["Juegos", "gj/prod/juegos.jpg"]]},
             {"type": "chips", "at": at("clásicas") - 0.15, "until": end("estilos.") + 0.1, "title": "PARA TODOS LOS GUSTOS", "y": 300, "items": [[at("clásicas"), "Clásicas"], [at("elegantes"), "Elegantes"], [at("modernos"), "Modernas"]]},
             {"type": "badge", "at": at("plata") - 0.05, "until": end(".925") + 0.5, "big": ".925", "small": "PLATA", "y": 330},
             {"type": "chips", "at": at("precios") - 0.1, "until": end("mayoreo,") + 0.15, "y": 420, "items": [[at("precios"), "Precios de mayoreo"]]},
             {"type": "chips", "at": at("necesidad") - 0.1, "until": end("casa.") + 0.2, "y": 420, "items": [[at("necesidad"), "Sin salir de casa"]]},
             URLC(at("Ingresa") - 0.05, end("negocio.") + 0.3)]
    hl = ["nuevos", "diseños", "colecciones", "clásicas", "elegantes", "modernos", ".925", "mayoreo,", "casa.", "grupojoyero.mx"]; last = "negocio."
elif V == "v3":
    shots = [(None, "IMG_9445.MOV", 0.5, .5), (("Aprovecha", 1, -0.05), "IMG_9058.MOV", 8.0, .5), (("Obtén", 1, -0.05), "IMG_9393.MOV", 2.0, .5), (("8%", 1, -0.2), "IMG_9126.MOV", 2.0, .45),
             (("Lo", 1, -0.05), "IMG_9439.MOV", 2.0, .5), (("Visita", 1, -0.05), "IMG_0454.MOV", 12.0, .5), (("directamente", 1, -0.1), "IMG_9128.MOV", 3.0, .5)]
    cards = [{"type": "stat", "at": at("Aprovecha") - 0.1, "until": end("Joyero.") + 0.1, "label": "DESCUENTOS", "value": "Por mayoreo", "sub": "en toda la tienda", "y": 280},
             {"type": "tiers", "at": at("Obtén") - 0.1, "until": end("$20,000.") + 0.6, "title": "ENTRE MÁS COMPRAS, MÁS AHORRAS", "y": 270,
              "items": [[at("5%"), "5%", "Desde $999"], [at("8%"), "8%", "Desde $10,000"], [at("13%"), "13%", "Desde $20,000"]]},
             {"type": "stat", "at": at("automáticamente") - 0.15, "until": end("carrito.") + 0.2, "label": "SE APLICA", "value": "Automático", "sub": "al agregar tus productos al carrito", "y": 280},
             URLC(at("Visita") - 0.05, at("selecciona") - 0.1),
             {"type": "phone", "at": at("selecciona") - 0.1, "until": at("directamente") - 0.05, "from": 0.0, "to": 0.12},
             {"type": "map", "at": at("directamente") - 0.05, "until": end("Taxco.") + 0.45, "title": "Desde Taxco", "sub": "PRECIOS DE MAYOREO", "mode": "taxco"}]
    hl = ["revender?", "descuentos", "mayoreo", "5%", "8%", "13%", "automáticamente", "grupojoyero.mx,", "Taxco."]; last = "Taxco."
elif V == "v4":
    shots = [(None, "IMG_0454.MOV", 14.0, .5), (("La", 1, -0.05), "IMG_9058.MOV", 3.0, .5), (("En", 1, -0.05), "IMG_8696.MOV", 3.0, .45), (("400", 1, -0.1), "IMG_9439.MOV", 1.0, .5),
             (("diferentes", 1, -0.1), "IMG_9126.MOV", 4.0, .45), (("Compra", 1, -0.1), "IMG_9445.MOV", 0.5, .5), (("Visita", 1, -0.05), "IMG_9128.MOV", 2.0, .5)]
    cards = [{"type": "chips", "at": at("emprender") - 0.15, "until": end("negocio?") + 0.2, "title": "¿TU PROPIO NEGOCIO?", "y": 300, "items": [[at("emprender"), "Emprende"], [at("invertir"), "Invierte"], [at("propio") - 0.05, "Tu propio negocio"]]},
             {"type": "chips", "at": at("joyería") - 0.1, "until": end("oportunidad.") + 0.2, "title": "VENTA DE JOYERÍA", "y": 300, "items": [[at("joyería"), "Joyería de plata"], [at("excelente") - 0.05, "Excelente oportunidad"]]},
             {"type": "stat", "at": at("400") - 0.15, "until": end("catálogo") + 0.2, "label": "MÁS DE", "value": "+400", "sub": "modelos para tu catálogo", "y": 250},
             {"type": "strip", "at": at("diferentes") - 0.1, "until": end("clientes.") + 0.3, "y": 420, "items": [[n, img] for n, d, img, k in CATS] + [["Juegos", "gj/prod/juegos.jpg"]]},
             {"type": "stat", "at": at("descuentos") - 0.1, "until": end("compra.", 2) + 0.2, "label": "DESCUENTOS DESDE", "value": "$999", "sub": "de compra", "y": 280},
             URLC(at("Visita") - 0.05, at("realiza") - 0.05),
             {"type": "phone", "at": at("realiza") - 0.05, "until": end("pedido.") + 0.25, "from": 0.34, "to": 0.62}]
    hl = ["emprender", "invertir", "negocio?", "400", "catálogo", "mayoreo", "descuentos", "$999", "grupojoyero.mx", "pedido."]; last = "pedido."
elif V == "v5":
    shots = [(None, "IMG_9439.MOV", 2.0, .5), (("Taxco,", 1, -0.1), "IMG_9058.MOV", 5.0, .5), (("En", 1, -0.05), "IMG_9406.MOV", 12.0, .5), (("Ahora", 1, -0.05), "IMG_8695.MOV", 3.0, .45),
             (("favoritos", 1, 0.0), "IMG_9393.MOV", 6.0, .5), (("Contamos", 1, -0.05), "IMG_9445.MOV", 1.0, .5), (("Ingresa", 1, -0.05), "IMG_9128.MOV", 4.0, .5)]
    cards = [{"type": "map", "at": at("Taxco,") - 0.1, "until": end("viajar?") + 0.2, "title": "Taxco, Guerrero", "sub": "JOYERÍA DE PLATA DE", "mode": "taxco"},
             {"type": "stat", "at": at("15") - 0.15, "until": end("experiencia") + 0.3, "label": "MÁS DE", "value": "+15", "sub": "años de experiencia", "y": 270},
             {"type": "badge", "at": at(".925") - 0.1, "until": end(".925") + 0.7, "big": ".925", "small": "PLATA", "y": 330},
             {"type": "phone", "at": at("consultar") - 0.1, "until": end("línea.") + 0.2, "from": 0.0, "to": 0.5},
             {"type": "chips", "at": at("envíos") - 0.1, "until": end("Canadá.") + 0.2, "title": "ENVÍOS A", "y": 300, "items": [[at("México,"), "México"], [at("Estados"), "Estados Unidos"], [at("Canadá.") - 0.05, "Canadá"]]},
             URLC(at("Ingresa") - 0.05, words[-1][1] + 0.3)]
    hl = ["surtir", "Taxco,", "viajar?", "15", "años", ".925", "catálogo,", "favoritos", "México,", "Canadá.", "grupojoyero.mx"]; last = "negocio."
else:   # v6: surtir desde el celular
    shots = [(None, "IMG_9058.MOV", 3.0, .5), (("Ingresa", 1, -0.05), "IMG_8695.MOV", 2.0, .45), (("explora", 1, -0.05), "IMG_9441.MOV", 0.0, .5),
             (("selecciona", 1, -0.05), "IMG_9393.MOV", 3.0, .5), (("Entre", 1, -0.05), "IMG_9126.MOV", 5.0, .45), (("Realiza", 1, -0.05), "IMG_0454.MOV", 18.0, .5),
             (("directamente", 1, -0.1), "IMG_9406.MOV", 30.0, .5), (("Visita", 1, -0.05), "IMG_9128.MOV", 1.0, .5)]
    cards = [{"type": "chips", "at": at("venta") - 0.1, "until": at("celular.") - 0.25, "title": "SI VENDES JOYERÍA", "y": 300, "items": [[at("venta"), "Venta de joyería"], [at("surtir") - 0.05, "Surte tu negocio"]]},
             {"type": "phone", "at": at("celular.") - 0.2, "until": end("Joyero,") + 0.25, "from": 0.0, "to": 0.12},
             {"type": "strip", "at": at("explora") - 0.1, "until": end("categorías,") + 0.4, "y": 420, "items": [[n, img] for n, d, img, k in CATS] + [["Juegos", "gj/prod/juegos.jpg"]]},
             {"type": "chips", "at": at("selecciona") - 0.1, "until": end("carrito.") + 0.2, "title": "ASÍ DE FÁCIL", "y": 300, "items": [[at("selecciona"), "Selecciona tus modelos"], [at("agrégalos"), "Agrégalos al carrito"]]},
             {"type": "tiers", "at": at("Entre") - 0.1, "until": end("descuento.") + 0.7, "title": "ENTRE MAYOR TU COMPRA, MAYOR TU DESCUENTO", "y": 270,
              "items": [[at("Entre"), "5%", "Desde $999"], [at("compra,"), "8%", "Desde $10,000"], [at("será"), "13%", "Desde $20,000"]]},
             {"type": "chips", "at": at("pago") - 0.1, "until": at("directamente") - 0.1, "y": 420, "items": [[at("pago"), "Pago en línea"], [at("recibe"), "Recibe tu mercancía"]]},
             {"type": "map", "at": at("directamente") - 0.05, "until": end("Guerrero.") + 0.35, "title": "Taxco, Guerrero", "sub": "DIRECTO DESDE", "mode": "taxco"},
             URLC(at("Visita") - 0.05, words[-1][1] + 0.3)]
    hl = ["celular.", "categorías,", "carrito.", "descuento.", "pago", "Taxco,", "Guerrero.", "grupojoyero.mx", "mayoreo."]; last = "mayoreo."
cut_t = []
for a, *_ in shots:     # cada ancla se busca DESPUÉS del corte anterior (evita confundir palabras comunes como "En")
    cut_t.append(0.0 if a is None else round(at(a[0], a[1], (cut_t[-1] + 0.3) if cut_t else 0.0) + a[2], 2))
for i in range(1, len(cut_t)):
    if cut_t[i] <= cut_t[i - 1] + 0.3: cut_t[i] = round(cut_t[i - 1] + 0.3, 2)
outro = {"at": round(words[-1][1] + 0.4, 2), "line": "grupojoyero.mx", "sub": "JOYERÍA DE PLATA .925 · TAXCO, GUERRERO"}
DUR = round(outro["at"] + 1.5, 2)
def clip_len(c): return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f"{CLIPS}/{c}"], capture_output=True, text=True).stdout)
shots_json, sh = [], []
for i, (a, clip, ss, fx) in enumerate(shots):
    dur = (cut_t[i + 1] if i + 1 < len(cut_t) else DUR) - cut_t[i]
    L = clip_len(clip); ss = max(0.0, min(ss, L - dur - 0.3))
    shots_json.append([clip, round(ss, 2), round(dur, 2), fx]); sh.append({"src": f"gj/shots/{V}_{i}.mp4", "at": cut_t[i], "until": round(cut_t[i] + dur, 2)})
props = {"duration": DUR, "shots": sh, "words": words, "highlight": hl, "cards": cards, "outro": outro}
if intro: props["intro"] = intro
json.dump(props, open(f"{D}/props_{V}.json", "w"), ensure_ascii=False); json.dump(shots_json, open(f"{D}/shots_{V}.json", "w"))
ev = {"duration": DUR, "whoosh": cut_t[1:], "pop": [c2[0] for c in cards if c["type"] in ("cats", "chips", "tiers") for c2 in c["items"]],
      "hit": [c["at"] + 0.05 for c in cards if c["type"] in ("badge", "stat")], "type": [[c["at"] + 0.15, c["at"] + 1.2] for c in cards if c["type"] == "url"], "riser": [c["at"] for c in cards if c["type"] == "url"][:1], "music": False, "sfx_db": -22}
json.dump(ev, open(f"{D}/events_{V}.json", "w"))
print(V, "duración", DUR, "| cortes", cut_t)
