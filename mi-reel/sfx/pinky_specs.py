"""Edit decisions for the Vestidos Pinky ads: builds the PinkyAd props and the SFX/music events per video.

Usage: python3 pinky_specs.py <job_dir> <name>   (job_dir holds prep/words.json and prep/cuts.json)
Writes job_dir/props.json (for `remotion render PinkyAd --props`) and job_dir/events.json (pinky_music.py).
Every overlay is anchored to a word of the transcript, so timings follow the real speech.
"""
import json, os, re, subprocess, sys
import cv2, numpy as np

JOB, NAME = sys.argv[1], sys.argv[2]
W = json.load(open(f"{JOB}/prep/words.json"))
JUMPS = json.load(open(f"{JOB}/prep/cuts.json"))
CLIP = f"pinky/{NAME}/clip.mp4"
DUR = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                            f"public/{CLIP}"], capture_output=True, text=True).stdout)
scene = subprocess.run(["ffmpeg", "-i", f"public/{CLIP}", "-vf", "select='gt(scene,0.25)',showinfo", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
SCENES = [float(x) for x in re.findall(r"pts_time:([0-9.]+)", scene)]

def bare(w): return re.sub(r"[^\wáéíóúñü%]", "", w.lower())
def at(word, n=1, after=0.0):
    """Start time of the n-th occurrence of `word` (bare match) after `after` seconds."""
    k = 0
    for s, e, w, *_ in W:
        if s >= after and bare(w) == bare(word):
            k += 1
            if k == n: return round(s, 2)
    raise SystemExit(f"palabra no encontrada: {word} #{n} después de {after}")
def end(word, n=1, after=0.0):
    t = at(word, n, after)
    return round(next(e for s, e, *_ in W if abs(round(s, 2) - t) < 0.006), 2)

URL = "tienda.vestidospinky.com"
CAT = "pinky/catalog_vestidos.jpg"
ov, punches, hl, em = [], [], [], []
BROLL = []

def face_track(t0, t1, step=0.2):
    """Face centre/width in the presenter clip (720x1280) every `step` s, smoothed, for the PiP framing."""
    cas = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
    cap = cv2.VideoCapture(f"public/{CLIP}")
    pts = []
    for t in np.arange(t0 - 0.2, t1 + 0.4, step):
        cap.set(cv2.CAP_PROP_POS_MSEC, max(0, t) * 1000); ok, f = cap.read()
        if not ok: continue
        fs = cas.detectMultiScale(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY), 1.1, 6, minSize=(90, 90))
        if len(fs):
            x, y, w, h = max(fs, key=lambda r: r[2] * r[3]); pts.append([round(float(t), 2), x + w / 2, y + h / 2, w])
    a = np.array(pts, float)
    for c in (1, 2, 3): a[:, c] = np.convolve(np.pad(a[:, c], 2, mode="edge"), np.ones(5) / 5, "valid")
    return [[round(r[0], 2), round(r[1]), round(r[2]), round(r[3])] for r in a]

if NAME in ("v1", "v2"):   # Black Friday, presentador de rojo, primer plano
    ov += [{"type": "price", "at": at("2000") - 0.05, "until": end("compra") + 0.3, "value": "$2,000"}]
    ov += [{"type": "catalog", "at": at("catálogo") - 0.15, "until": end("actualizado") + 0.25, "image": CAT}]
    ov += [{"type": "stack", "items": [[at("pijamas"), "PIJAMAS NUEVAS"]], "until": end("nuevas") + 0.4}]
    ov += [{"type": "money", "at": at("revender"), "until": min(DUR, end("ganancia") + 0.4)}]
    punches = [[at("black"), 0.08], [at("20"), 0.1], [at("2000"), 0.06], [at("500"), 0.1], [at("mayoreo"), 0.07]]
    hl = ["domingo", "descuento", "almacén", "negocio", "méxico", "pedido"]
    em = ["black", "friday", "20", "500", "mayoreo", "revender"]
    if NAME == "v1":
        ov += [{"type": "globe", "at": at("envíos") - 0.1, "until": end("méxico") + 0.2}]
        ov += [{"type": "url", "at": at("haz") - 0.1, "until": DUR, "text": URL}]
        punches += [[at("entra"), 0.08]]
    else:
        ov += [{"type": "url", "at": max(end("ganancia") - 0.9, at("revender") + 0.6), "until": DUR, "text": URL}]

elif NAME == "v3":         # voz en off sobre B-roll del almacén
    ov += [{"type": "stack", "items": [[at("ropa"), "ROPA DE MUJER"], [at("mayoreo"), "A PRECIO DE MAYOREO"]], "until": min(at("pues"), at("revenderlo")) - 0.05}]
    ov += [{"type": "money", "at": at("revenderlo"), "until": at("pues") + 0.1}]
    ov += [{"type": "price", "at": at("2000") - 0.1, "until": end("pesos") + 0.3, "value": "$2,000"}]
    ov += [{"type": "globe", "at": at("envíos") - 0.2, "until": end("méxico") + 0.25}]
    ov += [{"type": "money", "at": at("ingreso"), "until": end("extra") + 0.4}]
    ov += [{"type": "catalog", "at": at("así") - 0.1, "until": end("carrito") + 0.2, "image": CAT}]
    ov += [{"type": "stack", "items": [[at("tarjeta"), "TARJETA DE DÉBITO"], [at("crédito"), "CRÉDITO"], [at("efectivo"), "PAGO EN EFECTIVO"]], "until": at("enviamos") + 0.1}]
    ov += [{"type": "url", "at": at("enviamos") - 0.2, "until": DUR, "text": URL}]
    punches = [[at("black"), 0.08], [at("20"), 0.1], [at("500"), 0.1], [at("efectivo"), 0.06]]
    hl = ["negocio", "domingo", "descuento", "surtirla", "revenderla", "saldo", "surtirlo", "casa"]
    em = ["black", "friday", "20", "500"]

elif NAME == "v4":         # el gag del jefe + tutorial de compra en la laptop
    ov += [{"type": "stack", "items": [[at("pijamas"), "PIJAMAS"], [at("vestidos"), "VESTIDOS"], [at("blusas"), "BLUSAS"]], "until": at("ahora") + 0.2}]
    ov += [{"type": "stack", "items": [[at("mayoreo"), "PRECIOS DE MAYOREO"], [at("descuentos"), "DESCUENTOS"], [at("promociones"), "PROMOCIONES"]], "until": at("haz") + 0.3}]
    ov += [{"type": "url", "at": at("entra") - 0.1, "until": at("sencillo") + 0.3, "text": URL}]
    ov += [{"type": "stack", "items": [[at("prenda", 1, at("oprimes") - 0.1), "ELIGE LA PRENDA"], [at("talla"), "LA TALLA"], [at("cantidad"), "LA CANTIDAD"], [at("carrito"), "AL CARRITO"]], "until": at("descuentos", 1, at("carrito")) + 0.5}]
    punches = [[at("gritado"), 0.08], [at("harta"), 0.1], [at("jefa"), 0.08], [at("500"), 0.1], [at("renuncia"), 0.12]]
    hl = ["pinky", "negocio", "boutique", "casa", "sencillo", "compra", "empresa"]
    em = ["harta", "jefa", "500", "renuncia"]

elif NAME == "v5":         # anuncio propio armado con el stock (presentador de rojo + B-roll + laptop)
    ov += [{"type": "stack", "items": [[at("vestidos"), "VESTIDOS"], [at("blusas"), "BLUSAS"]], "until": at("almacén") + 0.2}]
    ov += [{"type": "stack", "items": [[at("blusas", 2), "BLUSAS"], [at("vestidos", 2), "VESTIDOS"], [at("suéteres"), "SUÉTERES"], [at("pijamas"), "PIJAMAS"]], "until": at("para", 2) - 0.05}]
    ov += [{"type": "money", "at": at("ingreso"), "until": end("extra") + 0.1}]
    ov += [{"type": "stack", "items": [[at("calidad", 2), "PRENDAS DE CALIDAD"], [at("completamente"), "COMPLETAMENTE NUEVAS"]], "until": end("nuevas") + 0.1}]
    ov += [{"type": "globe", "at": at("te", 2) - 0.05, "until": end("casa") + 0.05}]
    ov += [{"type": "url", "at": at("tienda") - 0.1, "until": DUR, "text": URL}]
    b1 = (at("de", 1, at("tenemos", 2)), at("para", 2) - 0.05); b3 = (at("así") - 0.02, DUR)
    BROLL = [{"src": "pinky/v5/aisles.mp4", "at": b1[0], "until": b1[1], "from": 0, "pip": face_track(*b1)},
             {"src": "pinky/v5/racks.mp4", "at": at("todo"), "until": end("nuevas") + 0.05, "from": 0},
             {"src": "pinky/v5/laptop.mp4", "at": b3[0], "until": b3[1], "from": 0.5, "pip": face_track(*b3)}]
    punches = [[at("ropa"), 0.06], [at("mayoreo"), 0.08], [at("500"), 0.1], [at("negocio", 2), 0.06]]
    hl = ["calidad", "almacén", "negocio", "emprender", "pedido"]
    em = ["mayoreo", "500"]

elif NAME == "v6":         # "¿Qué compras con $1,000?": dos tomas POV unidas, conteo de 12 prendas con su equivalente en la tienda
    PROD = json.load(open("public/pinky/v6/prod/index.json"))
    # momento en que cada prenda aparece en cuadro (revisado a mano sobre el video), en orden de PROD
    T12 = [5.0, 6.8, 8.2, 9.8, 11.1, 14.6, 20.5, 23.4, 28.6, 31.0, 35.7, 39.1]
    for k, (t0, pr) in enumerate(zip(T12, PROD)):
        t1 = T12[k + 1] - 0.02 if k + 1 < len(T12) else t0 + 2.2
        ov += [{"type": "count", "at": t0, "until": round(min(t1, t0 + 3.2), 2), "n": k + 1, "total": 12,
                "image": f"pinky/v6/prod/{pr['handle']}.jpg", "label": f"MOD. {pr['mod'].upper()}"}]
    ov += [{"type": "price", "at": at("mil") - 0.05, "until": end("pinky") + 0.3, "value": "$1,000"}]
    ov += [{"type": "stack", "items": [[at("hombre"), "HOMBRE"], [at("mujer"), "MUJER"], [at("niña"), "NIÑA"]], "until": at("además") - 0.05}]
    ov += [{"type": "price", "at": at("1000") - 0.05, "until": at("12") - 0.05, "value": "$1,000"}]
    ov += [{"type": "countgrid", "at": at("12"), "until": at("para", 1, at("precio", 2)) - 0.05, "images": [f"pinky/v6/prod/{pr['handle']}.jpg" for pr in PROD]}]
    ov += [{"type": "money", "at": at("obtener"), "until": end("negocio", 1, at("ganancia")) + 0.2}]
    ov += [{"type": "catalog", "at": at("tienda", 1, at("entra")) - 0.15, "until": at("para", 1, at("variedad")) - 0.05, "image": CAT}]
    ov += [{"type": "url", "at": at("para", 1, at("variedad")), "until": DUR, "text": URL}]
    ov += [{"type": "globe", "at": at("enviamos") - 0.25, "until": DUR}]
    punches = [[at("mil"), 0.08], [at("500"), 0.1], [at("12"), 0.1]]
    hl = ["pinky", "precio", "corta", "rosa", "café", "abierto", "terminado", "elegir", "negocio", "variedad", "pedido", "casa"]
    em = ["500", "12"]

elif NAME.startswith("s"):   # serie dic 2026: presentadora a cámara (blusa rosa) + B-roll del almacén, la tienda y sus prendas
    BL = {}
    REC_AT = {}
    REC_LEN = {} if not os.environ.get("PINKY_REC") else {k: float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f"public/pinky/p8/rec/{k}.mp4"],
                                       capture_output=True, text=True).stdout) for k in ("home", "cats", "blusas", "vestidos", "prod")}
    WEB = {"w_home": ("home", 0, 2300), "w_cats": ("home", 2750, 1150), "w_blusas": ("blusas", 650, 3000),
           "w_vestidos": ("vestidos", 650, 3000), "w_prod": ("prod", 0, 2600)}   # captura, y inicial, recorrido (px de la captura de 810)
    def card(icon, title, sub=None, t0=None, t1=None, side=None):
        """Tarjeta flotante de vidrio rosa junto a la cara (texto = lo que dice la presentadora)."""
        o = {"type": "card", "at": round(t0, 2), "until": round(min(t1 if t1 else t0 + 1.9, DUR), 2), "icon": icon, "title": title}
        if sub: o["sub"] = sub
        if side: o["side"] = side
        ov.append(o)
    def B(src, t0, t1, pip=True, frm=0.0):
        """B-roll de public/pinky/p8/broll/<src>.mp4 entre t0 y t1 (recortado al largo del clip), con la presentadora en círculo."""
        f = f"public/pinky/p8/broll/{src}.mp4"
        if f not in BL:
            BL[f] = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f],
                                         capture_output=True, text=True).stdout)
        if src in WEB and not os.environ.get("PINKY_REC"):   # v2/v3: la tienda se desliza dentro del teléfono (al cliente le ENCANTA: no cambiar)
            img, y0, rng = WEB[src]; t0, t1 = round(t0, 2), round(min(t1, DUR), 2)
            o = {"type": "phone", "at": t0, "until": t1, "image": f"pinky/p8/web/{img}.jpg", "y0": y0 + int(frm * 500),
                 "y1": y0 + int(frm * 500) + int(min(rng, 700 * (t1 - t0) + 300))}
            if pip: o["pip"] = face_track(t0, t1)
            ov.append(o); return
        if src in WEB:   # alternativa (PINKY_REC=1): grabación real de la tienda; el cliente prefirió las capturas deslizándose
            rec = src[2:]; t0, t1 = round(t0, 2), round(min(t1, DUR), 2)
            fr = REC_AT.get(rec, frm * 4.0)
            if fr + (t1 - t0) > REC_LEN[rec] - 0.2: fr = max(0.0, REC_LEN[rec] - 0.2 - (t1 - t0))
            REC_AT[rec] = fr + (t1 - t0)
            o = {"type": "phone", "at": t0, "until": t1, "video": f"pinky/p8/rec/{rec}.mp4", "from": round(fr, 2)}
            if pip: o["pip"] = face_track(t0, t1)
            ov.append(o); return
        t1 = round(min(t1, t0 + BL[f] - frm - 0.05, DUR), 2); t0 = round(t0, 2)
        b = {"src": f"pinky/p8/broll/{src}.mp4", "at": t0, "until": t1, "from": frm}
        if pip: b["pip"] = face_track(t0, t1)
        BROLL.append(b)
    def Bs(srcs, t0, t1, pip=True):
        """v3: varias tomas de video repartidas en el tramo (más dinámico que una sola, y sin fotos)."""
        n = len(srcs); d = (t1 - t0) / n
        for k, sname in enumerate(srcs): B(sname, t0 + k * d, t0 + (k + 1) * d if k < n - 1 else t1, pip)
    def A(word, n=1, after=0.0): return at(word, n, after)
    def E(word, n=1, after=0.0): return end(word, n, after)
    def price100():
        e = E("pesos", 1, A("100")); nxt = next((w[0] for w in W if w[0] > e), DUR)
        ov.append({"type": "price", "at": A("100") - 0.05, "until": round(min(e + 0.35, nxt + 0.1), 2), "value": "$100"})
    def url(t): ov.append({"type": "url", "at": round(t, 2), "until": DUR, "text": URL})
    def globe():   # v4: sin globo (era imagen): video del almacén de donde salen los pedidos + tarjeta de envíos
        t0, t1 = A("envíos") - 0.15, E("méxico", 1, A("envíos")) + 0.2
        Bs(["s7279", "s7251"], t0, t1); card("truck", "ENVÍOS A", "TODO MÉXICO", t0 + 0.05, t1)

    if NAME == "s1":   # "cómo invertiría mis primeros $3,000"
        card("search", "BUSCANDO", "PROVEEDORES", A("buscando"), A("encontré") - 0.05)
        card("factory", "FÁBRICA MEXICANA", "ROPA DE MUJER", A("fábrica"), E("mujer") + 0.4)
        ov += [{"type": "price", "at": A("3000") - 0.05, "until": E("pesos") + 0.35, "value": "$3,000"}]
        B("s7269", A("negocio") - 0.05, E("ropa") + 0.25, pip=False)
        B("s7250", A("buscando"), A("encontré") - 0.05)
        B("s7276", A("fábrica"), E("mujer") + 0.1)
        ov += [{"type": "stack", "items": [[A("precio"), "PRECIO DE MAYOREO"]], "until": E("mayoreo") + 0.5}]
        B("w_home", A("entra") - 0.05, DUR)
        url(A("arma") - 0.1)
        punches = [[A("3000"), 0.1], [A("pinky"), 0.06], [A("entra"), 0.06]]
        hl = ["negocio", "proveedores", "mayoreo", "pedido"]; em = ["3000"]

    elif NAME == "s2":  # "necesitas conocer este proveedor"
        card("factory", "FABRICANTES", "ROPA DE MUJER", A("fabricantes"), E("mujer") + 0.3)
        card("ruler", "TALLAS", "Y MODELOS", A("tallas"), A("100") - 0.1)
        card("home", "SIN VIAJAR", "COMPRA EN LÍNEA", A("viajar") - 0.1, E("mercancía") + 0.3)
        B("s7251", A("necesitas"), E("pedido") + 0.1)
        B("s7245", A("fabricantes") - 0.05, E("mayoreo") + 0.15, pip=False)
        ov += [{"type": "stack", "items": [[A("500"), "+500 MODELOS"], [A("90"), "+90 MIL PRENDAS EN STOCK"]], "until": E("stock") + 0.3}]
        Bs(["s7247", "s7268"], A("muchísima") - 0.05, E("clientas") + 0.1, pip=False)
        Bs(["s7280", "s7272"], A("casuales") - 0.05, A("100") - 0.1)
        price100()
        B("s7279", A("surtir") - 0.05, A("porque") - 0.05)
        globe()
        B("w_home", A("entra") - 0.05, A("elige") - 0.05)
        B("w_blusas", A("elige") - 0.05, DUR)
        url(A("conoce") - 0.1)
        punches = [[A("negocio"), 0.06], [A("500"), 0.1], [A("100"), 0.08], [A("entra"), 0.06]]
        hl = ["proveedor", "fabricantes", "variedad", "tallas", "viajar", "resurtido"]; em = ["500", "mayoreo"]

    elif NAME == "s3":  # "si hoy tuviera que empezar desde cero"
        card("money", "POCO DINERO", None, A("poco"), E("dinero") + 0.8)
        card("users", "AMIGAS", "Y CONOCIDAS", A("amigas"), A("través") - 0.05)
        card("camera", "REDES SOCIALES", None, A("redes"), E("sociales") + 0.5)
        card("ruler", "ESTILOS", "Y TALLAS", A("estilos"), E("tallas") + 0.5)
        ov += [{"type": "stack", "items": [[A("primero"), "PASO 1: EL PRODUCTO"]], "until": A("primero") + 1.7}]
        ov += [{"type": "stack", "items": [[A("después"), "PASO 2: LA FÁBRICA"]], "until": A("después") + 1.7}]
        B("s7250", A("fábrica") - 0.05, E("mayoreo") + 0.1)
        B("s7276", A("ejemplo") - 0.05, A("500") - 0.1, pip=False)
        ov += [{"type": "stack", "items": [[A("500"), "+500 MODELOS"], [A("90000"), "+90,000 PRENDAS EN STOCK"]], "until": A("menos") - 0.05}]
        price100()
        ov += [{"type": "stack", "items": [[A("empezaría"), "PASO 3: VENDER"]], "until": A("empezaría") + 1.7}]
        Bs(["s7274", "s7283"], A("seleccionando") - 0.05, A("ofrecería") - 0.05)
        ov += [{"type": "stack", "items": [[A("whatsapp"), "WHATSAPP"], [A("instagram"), "INSTAGRAM"]], "until": A("reinvertiría") - 0.05}]
        ov += [{"type": "money", "at": A("reinvertiría"), "until": E("negocio", 1, A("reinvertiría")) + 0.3}]
        B("w_home", A("conocer") - 0.05, A("hacen") - 0.05)
        globe(); url(A("recomiendo") - 0.1)
        punches = [[A("cero"), 0.1], [A("pinky"), 0.06], [A("500"), 0.1]]
        hl = ["dinero", "fábrica", "tallas", "ganancias", "emprender"]; em = ["500"]

    elif NAME == "s4":  # "ingresos extra sin dejar tu trabajo"
        card("check", "SIN DEJAR", "TU TRABAJO", A("dejar"), E("trabajo") + 0.6)
        card("home", "DESDE CASA", None, A("desde"), E("casa") + 0.7)
        card("camera", "FOTOGRAFÍAS", None, A("fotografías") - 0.1, A("empezar", 1, A("tomarles")) - 0.05)
        card("factory", "FABRICANTES", None, A("fabricantes"), E("fabricantes") + 1.0)
        ov += [{"type": "money", "at": A("ingresos"), "until": E("extra") + 0.35}]
        B("s7269", A("revender") - 0.05, E("casa") + 0.1)
        Bs(["s7247", "s7282"], A("comprar") - 0.05, A("tomarles") - 0.05)
        B("s7281", A("tomarles") - 0.05, A("empezar", 1, A("tomarles")) - 0.05, pip=False)
        ov += [{"type": "stack", "items": [[A("amigas"), "AMIGAS"], [A("compañeras"), "COMPAÑERAS DE TRABAJO"], [A("redes"), "REDES SOCIALES"]], "until": E("sociales") + 0.3}]
        B("w_blusas", A("encuentras") - 0.05, A("100") - 0.1)
        price100()
        ov += [{"type": "stack", "items": [[A("500"), "+500 MODELOS"], [A("variedad"), "VARIEDAD DE TALLAS"]], "until": E("tallas") + 0.3}]
        B("s7250", A("fabricantes") - 0.05, A("hacen") - 0.05, pip=False)
        globe()
        B("w_prod", A("así") - 0.05, E("página") + 0.1)
        B("w_home", A("visita") - 0.05, DUR)
        url(A("descubre") - 0.1)
        punches = [[A("extra"), 0.08], [A("100"), 0.08], [A("500"), 0.1], [A("visita"), 0.06]]
        hl = ["trabajo", "casa", "mayoreo", "fabricantes", "página", "vender"]; em = ["500"]

    elif NAME == "s5":  # "les voy a enseñar qué modelos elegiría"
        card("heart", "FÁCIL DE", "COMBINAR", A("fácil"), E("combinar") + 0.4)
        card("hanger", "BOUTIQUE", "O REDES SOCIALES", A("boutique"), E("sociales") + 0.3)
        card("ruler", "ESTILOS", "Y TALLAS", A("estilos", 1, A("boutique")), E("tallas") + 0.4)
        B("s7252", A("tienda") - 0.05, E("mayoreo") + 0.15, pip=False)
        B("w_cats", A("catálogo") - 0.15, A("miren") - 0.05)
        B("s7280", A("miren") - 0.05, E("combinar") + 0.15)
        Bs(["s7245", "s7247", "s7268"], A("también") - 0.05, E("estilos") + 0.1, pip=False)
        ov += [{"type": "stack", "items": [[A("pantalones"), "PANTALONES"], [A("vestidos", 1, A("pantalones")), "VESTIDOS"], [A("suéteres"), "SUÉTERES"]], "until": E("estilos") + 0.2}]
        price100()
        ov += [{"type": "stack", "items": [[A("500"), "+500 MODELOS"]], "until": E("diferentes", 1, A("500")) + 0.3}]
        B("s7245", A("boutique") - 0.05, A("elegiría", 1, A("boutique")) - 0.05)
        Bs(["s7272", "s7283"], A("elegiría", 1, A("boutique")) - 0.05, E("clientas") + 0.1)
        B("w_blusas", A("dejo") - 0.05, DUR)
        url(A("dejo") + 0.3)
        punches = [[A("mayoreo"), 0.06], [A("blusa"), 0.08], [A("100"), 0.08], [A("500"), 0.1]]
        hl = ["revender", "combinar", "estilos", "boutique", "clientas", "precios"]; em = ["500"]

    elif NAME == "s6":  # "3 cosas que debes buscar en tu proveedor"
        card("search", "TU PROVEEDOR", "3 COSAS", A("buscar"), E("proveedor") + 0.5)
        card("users", "DIFERENTES", "CLIENTAS", A("diferentes"), E("clientas") + 0.4)
        card("box", "RESURTIR", "TU NEGOCIO", A("resurtir"), DUR)
        ov += [{"type": "stack", "items": [[A("primera"), "1. EL PRECIO"]], "until": E("precio", 1, A("primera")) + 0.5}]
        ov += [{"type": "money", "at": A("margen"), "until": E("revender") + 0.3}]
        ov += [{"type": "stack", "items": [[A("segunda"), "2. LA VARIEDAD"]], "until": E("variedad") + 0.5}]
        Bs(["s7268", "s7274"], A("opciones") - 0.05, E("clientas") + 0.1)
        ov += [{"type": "stack", "items": [[A("tercera"), "3. DISPONIBILIDAD"]], "until": E("mercancía") + 0.4}]
        B("s7279", A("disponibilidad") - 0.05, A("porque") - 0.05)
        B("s7250", A("resurtir") - 0.1, DUR)
        url(A("resurtir") - 0.1)
        punches = [[A("tres"), 0.1], [A("primera"), 0.06], [A("segunda"), 0.06], [A("tercera"), 0.06]]
        hl = ["proveedor", "ganancia", "clientas", "negocio"]; em = ["tres"]

    elif NAME == "s7":  # "en lugar de gastar $2,000 en ropa para ti"
        card("heart", "MODA", None, A("moda"), E("moda") + 1.0)
        card("tag", "PRECIO", "DE MAYOREO", A("precios"), E("mayoreo") + 0.4)
        card("phone", "TU CATÁLOGO", None, A("crear"), E("catálogo") + 0.4)
        card("home", "DESDE CASA", None, A("desde", 1, A("vender")), E("casa", 1, A("vender")) + 0.4)
        card("trend", "REINVIERTE", None, A("reinvertir"), E("mercancía") + 0.3)
        Bs(["s7247", "s7283"], A("moda") - 0.05, E("gusto") + 0.1)
        ov += [{"type": "price", "at": A("2000") - 0.05, "until": E("ti") + 0.25, "value": "$2,000"}]
        ov += [{"type": "money", "at": A("utilizas"), "until": E("negocio") + 0.3}]
        B("s7251", A("fábrica") - 0.05, E("mayoreo") + 0.1)
        ov += [{"type": "stack", "items": [[A("blusas"), "BLUSAS"], [A("vestidos", 1, A("blusas")), "VESTIDOS"], [A("pantalones"), "PANTALONES"]], "until": E("catálogo") + 0.2}]
        Bs(["s7280", "s7247", "s7245"], A("blusas") - 0.05, E("catálogo") + 0.1)
        B("s7283", A("ofrecer") - 0.05, E("sociales") + 0.1, pip=False)
        B("s7269", A("reinvertir") - 0.05, E("mercancía") + 0.1)
        B("w_home", A("visita") - 0.05, DUR)
        url(A("visita"))
        punches = [[A("moda"), 0.06], [A("2000"), 0.1], [A("pinky"), 0.06], [A("visita"), 0.06]]
        hl = ["ropa", "negocio", "mayoreo", "catálogo", "casa", "inversión"]; em = ["2000"]

    elif NAME == "s8":  # recorrido por la tienda en línea
        card("home", "SIN SALIR", "DE CASA", A("salir"), E("casa") + 0.4)
        card("phone", "DESDE TU", "CELULAR", A("desde", 1, A("consultar")), E("celular") + 0.3, side="r")
        card("money", "TU PRESUPUESTO", None, A("presupuesto"), E("presupuesto") + 0.8)
        B("s7289", A("fábrica") - 0.05, E("casa") + 0.1)
        B("w_home", A("enseñar") - 0.05, A("aquí") - 0.05)
        B("w_cats", A("aquí") - 0.05, A("tienen") - 0.05)
        ov += [{"type": "stack", "items": [[A("500"), "+500 MODELOS"]], "until": A("tienen") - 0.05}]
        ov += [{"type": "stack", "items": [[A("90000"), "+90,000 PRENDAS EN STOCK"]], "until": A("100") - 0.1}]
        B("w_blusas", A("tienen") - 0.05, E("pesos") + 0.1)
        price100()
        B("w_cats", A("revisar") - 0.05, A("elegir") - 0.05, frm=1.0)
        B("w_vestidos", A("elegir") - 0.05, A("seleccionar") - 0.05)
        B("w_prod", A("seleccionar") - 0.05, E("celular") + 0.1)
        ov += [{"type": "stack", "items": [[A("categorías"), "CATEGORÍAS"], [A("modelos", 1, A("elegir")), "MODELOS"], [A("tallas"), "TALLAS"], [A("precios"), "PRECIOS"]], "until": E("celular") + 0.2}]
        B("s7288", A("armar") - 0.05, E("presupuesto") + 0.2, pip=False)
        globe()
        B("w_blusas", A("entra") - 0.05, DUR, frm=0.4)
        url(A("prepara") - 0.1)
        punches = [[A("fábrica"), 0.06], [A("500"), 0.1], [A("100"), 0.08], [A("entra"), 0.06]]
        hl = ["casa", "tienda", "celular", "presupuesto", "negocio", "mayoreo"]; em = ["500"]

# ---------- cara del presentador en todo el clip (para colocar subtítulos e íconos sin taparla) ----------
def faces_all(step=0.2):
    cas = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
    prof = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_profileface.xml")
    cap = cv2.VideoCapture(f"public/{CLIP}"); out = []
    for t in np.arange(0, DUR, step):
        cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000); ok, f = cap.read()
        if not ok: continue
        g = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)
        fs = [r for r in cas.detectMultiScale(g, 1.1, 7, minSize=(55, 55))]
        if not fs:   # de perfil (mirando la laptop): detector de perfil en ambas direcciones
            fs = [r for r in prof.detectMultiScale(g, 1.1, 6, minSize=(55, 55))]
            fs += [(g.shape[1] - x - w, y, w, h) for x, y, w, h in prof.detectMultiScale(cv2.flip(g, 1), 1.1, 6, minSize=(55, 55))]
        if fs:
            x, y, w, h = max(fs, key=lambda r: r[2] * r[3]); out.append([round(float(t), 2), int(x + w / 2), int(y + h / 2), int(w)])
    # una cara real persiste: exige 2 vecinos en ±0,45 s con centro y tamaño parecidos (quita falsos positivos en la ropa)
    def ok(a):
        n = sum(1 for b in out if b is not a and abs(b[0] - a[0]) <= 0.45 and abs(b[1] - a[1]) < 0.35 * a[3]
                and abs(b[2] - a[2]) < 0.35 * a[3] and 0.7 < b[3] / a[3] < 1.4)
        return n >= 2
    return [a for a in out if ok(a)]
HDS = "_hd" if (os.environ.get("PINKY_HD") or os.path.exists(f"public/pinky/{NAME}/plate_hd.mp4")) else ""   # v4: cara restaurada a 1080 (pinky_hd.py)
FACES = [] if NAME in ("v3", "v6") else faces_all()   # v3: voz en off sin presentador (la ropa daba falsos positivos)

# ---------- íconos que apoyan lo que se dice (Fluent Emoji 3D + imágenes de dinero del cliente) ----------
ICONS = {  # el cliente pidió quitar todos los stickers salvo los de dinero
    "pesos": "money_bag", "ganancia": "money_bag", "ganancias": "money_bag", "ingreso": "money_bag", "ganar": "money_bag",
}
import unicodedata
def plain(w): return "".join(c for c in unicodedata.normalize("NFD", bare(w)) if unicodedata.category(c) != "Mn")
busy = [(o["at"], o["until"]) for o in ov if o["type"] in ("globe", "catalog", "money", "countgrid")] + [(b["at"], b["until"]) for b in BROLL if not b.get("pip")]
last, used = -9.0, {}
for s0, e0, w, *_ in W:
    ic = ICONS.get(plain(w)) if not NAME.startswith("s") else None   # v4 serie: ni una sola imagen (sin stickers)
    if not ic or s0 - last < 1.3 or any(a - 0.2 <= s0 < b + 0.1 for a, b in busy) or used.get(ic, -9) > s0 - 6: continue
    src = f"pinky/icons/{ic}.png" if ic.startswith("money_") else f"pinky/icons/{ic}.webp"
    ov.append({"type": "icon", "at": round(s0 - 0.05, 2), "until": round(min(DUR, s0 + 1.5), 2), "src": src})
    last, used[ic] = s0, s0

# ---------- lugar de cada ícono: donde menos tape a la persona (máscara u2net_human_seg) ----------
import os, onnxruntime as ort
U2NET = os.environ.get("U2NET", os.path.expanduser("~/.cache/replica/u2net_human_seg.onnx"))
SESS = ort.InferenceSession(U2NET, providers=["CPUExecutionProvider"]); INP = SESS.get_inputs()[0].name
def person_mask(t, src=None, t_src=None):
    cap = cv2.VideoCapture(f"public/{src or CLIP}"); cap.set(cv2.CAP_PROP_POS_MSEC, (t if t_src is None else t_src) * 1000)
    ok, f = cap.read()
    if not ok: return np.zeros((1920, 1080), np.float32)
    rgb = cv2.cvtColor(f, cv2.COLOR_BGR2RGB).astype(np.float32)
    x = cv2.resize(rgb, (320, 320), interpolation=cv2.INTER_AREA) / max(rgb.max(), 1)
    x = (x - [0.485, 0.456, 0.406]) / [0.229, 0.224, 0.225]
    m = SESS.run(None, {INP: x.transpose(2, 0, 1)[None].astype(np.float32)})[0][0, 0]
    m = (m - m.min()) / (m.max() - m.min() + 1e-8)
    return cv2.resize(m, (1080, 1920)) if m.max() > 0.5 else np.zeros((1920, 1080), np.float32)
S_IC, CY = 270, 1200 if NAME.startswith("s") else {"v1": 1200, "v2": 1200, "v5": 1200}.get(NAME, 1000)
for o in [o for o in ov if o["type"] == "icon"]:
    br = next((b for b in BROLL if b["at"] <= o["at"] < b["until"]), None)
    ms = [person_mask(t) if not br else person_mask(t, br["src"], t - br["at"] + br.get("from", 0)) for t in (o["at"] + 0.1, (o["at"] + o["until"]) / 2, o["until"] - 0.1)]
    M = np.maximum.reduce(ms)
    rows = np.where(M.max(1) > 0.5)[0]; head = rows[0] if len(rows) else 2000
    best = None
    for x in (40, 405, 770):
        for y in (140, 380, 620, 860, 1100, 1340):
            sc = float(M[y:y + S_IC, x:x + S_IC].mean())
            if head - 240 < y + S_IC and y < head and len(rows): sc += 0.35   # franja sobre la cabeza: ahí puede ir el subtítulo
            if CY - 130 < y + S_IC and y < CY + 170: sc += 0.5                # subtítulo en el pecho
            if br and br.get("pip") and x + S_IC > 545 and y < 695 and y + S_IC > 265: sc += 1.0
            if y + S_IC > 1550: sc += 0.3
            sc += 0.00008 * abs(y - 500)
            if best is None or sc < best[0]: best = (sc, x, y)
    o["x"], o["y"] = best[1], best[2]

FULL = [o["at"] for o in ov if o["type"] in ("globe", "catalog")]
SENT = []
if NAME.startswith("s"):   # v3: cambio de encuadre al inicio de cada frase (sin tocar el audio), al menos cada 1,4 s; sin whoosh
    for w0, w1 in zip(W, W[1:]):
        if re.search(r"[.,;:?!]$", w0[2]) and all(abs(w1[0] - 0.03 - c) > 1.4 for c in JUMPS):
            JUMPS.append(round(w1[0] - 0.03, 2)); SENT.append(round(w1[0] - 0.03, 2))
cuts = sorted(set(round(c, 2) for c in JUMPS))
flashes = sorted(set([round(c, 2) for c in SCENES] + FULL + [b["at"] for b in BROLL] + [o["at"] for o in ov if o["type"] == "phone"]))
if NAME == "v6": flashes = sorted(set(JUMPS + FULL))   # tomas POV con paneos rápidos: destello solo en la unión y en globo/catálogo
props = {"clip": CLIP, "duration": round(DUR, 3), "words": W, "cuts": cuts, "flashes": flashes,
         "punches": punches, "highlight": hl, "emph": em, "overlays": ov, "broll": BROLL, "faces": FACES,
         **({"look": "pro", "matte": f"pinky/{NAME}/matte.webm"} if NAME.startswith("s") and os.path.exists(f"public/pinky/{NAME}/matte.webm") else {}),
         # v3: presentadora integrada en el estudio (pinky_studio.py): la toma base y la persona con alfa para el texto detrás
         **({"clip": f"pinky/{NAME}/plate{HDS}.mp4", "matte": f"pinky/{NAME}/person{HDS}.webm"} if NAME.startswith("s") and os.path.exists(f"public/pinky/{NAME}/plate.mp4") else {}),
         "captionY": 1200 if NAME.startswith("s") else {"v1": 1200, "v2": 1200, "v5": 1200}.get(NAME, 1000)}  # primer plano en v1/v2/v5: subtítulos al pecho
json.dump(props, open(f"{JOB}/props.json", "w"), ensure_ascii=False)

# SFX (pinky_lib): whoosh on every cut and b-roll change, riser into the globe/catalog, sparkle on the first
# frame and on big yellow words, pop on each list bar, ka-ching on prices/money, typing on the URL. No music.
emw = {bare(x) for x in em}
em_t = [w[0] for w in W if bare(w[2]) in emw]
whoosh = sorted(set(cuts + flashes + [o["at"] for o in ov if o["type"] == "money"]) - set(FULL) - set(SENT))
if NAME.startswith("s"):   # serie: el whoosh no pisa palabras (tapaba "surtir"); va al hueco entre palabras más cercano (±0,35 s)
    gaps = [(a[1], b[0]) for a, b in zip(W, W[1:]) if b[0] - a[1] >= 0.06]
    def snap(t):
        if any(abs(t - c) < 0.02 for c in cuts): return t
        best = min(gaps, key=lambda g: 0 if g[0] <= t <= g[1] else min(abs(t - g[0]), abs(t - g[1])), default=None)
        if best and (best[0] - 0.35 <= t <= best[1] + 0.35): return round(min(max(t, best[0] + 0.02), best[1] - 0.02), 2)
        w = next((w for w in W if w[1] > t), None)   # sin hueco cerca: el pico va justo antes de la palabra
        return round(max(0.05, w[0] - 0.22), 2) if w else t
    whoosh = sorted(set(snap(t) for t in whoosh))
else:
    snap = lambda t: t
# el ka-ching tapaba la cifra ("de 100" se oía "300"): en la serie va en la primera pausa tras la palabra
def cash_t(t):
    if not NAME.startswith("s"): return round(t + 0.05, 2)
    for a, b in zip(W, W[1:]):
        if a[1] >= t + 0.1 and b[0] - a[1] >= 0.12 and a[1] - t < 1.6: return round(a[1] + 0.02, 2)
    return round(t + 0.05, 2)
events = {"duration": round(DUR, 3), "whoosh": whoosh, "riser": FULL,
          "sparkle": [0.05] + em_t[:: 2],
          "pop": [snap(i[0] - 0.1) for o in ov if o["type"] == "stack" for i in o["items"]] + [o["at"] for o in ov if o["type"] == "count"]
                 + [snap(o["at"] - 0.05) for o in ov if o["type"] == "card"]
                 + [o["at"] + 0.06 * k for o in ov if o["type"] == "countgrid" for k in range(0, len(o["images"]), 3)],
          "cash": sorted(set(cash_t(o["at"]) for o in ov if o["type"] in ("price", "money", "icon"))),
          "type": [[o["at"] + 0.15, o["at"] + 1.2] for o in ov if o["type"] == "url"],
          "music": False, "sfx_db": -20}
json.dump(events, open(f"{JOB}/events.json", "w"))
print(f"{NAME}: {DUR:.1f}s, {len(ov)} gráficos ({sum(o['type'] == 'icon' for o in ov)} íconos), {len(FACES)} caras, {len(cuts)} cortes, {len(flashes)} transiciones")
