"""Props de PacoPlata.tsx para cada guion, anclados a las palabras de la narración (paco_voz.py).

  python3 -I paco_specs.py g1 voz/g1_fem.json paco/voz/g1_fem.wav out_props.json
El 3er argumento es la ruta del audio relativa a public/. Las escenas se ubican por palabra, así sirven para
cualquier voz (femenina o masculina) sin tocar tiempos a mano.
"""
import json
import re
import sys
import unicodedata

G, WJ, VOZ, OUT = sys.argv[1:5]
d = json.load(open(WJ, encoding="utf-8"))
W, DUR = d["words"], d["duration"]


def norm(w):
    w = unicodedata.normalize("NFD", w.lower())
    return re.sub(r"[^a-z0-9ñ.%]", "", "".join(c for c in w if unicodedata.category(c) != "Mn")).strip(".")


def idx(word, n=1, after=0.0):
    k = 0
    for i, w in enumerate(W):
        if w["s"] >= after - 1e-3 and norm(w["w"]) == norm(word):
            k += 1
            if k == n:
                return i
    raise SystemExit(f"{G}: no encuentro '{word}' (#{n}) después de {after:.2f}s")


def A(word, n=1, after=0.0):
    return W[idx(word, n, after)]["s"]


def E(word, n=1, after=0.0):
    return W[idx(word, n, after)]["e"]


def S(i):  # inicio de frase i
    return next(w["s"] for w in W if w["sent"] == i)


def SE(i):  # fin de frase i
    return [w["e"] for w in W if w["sent"] == i][-1]


NS = max(w["sent"] for w in W) + 1
heroes, widgets, chapters, tags, sfx = [], [], [], [], []
glints = [S(i) - 0.08 for i in range(1, NS)]


def hero(kind, at, until, tarnish=None, scale=0.82, y=420):
    h = {"kind": kind, "at": at, "until": until, "scale": scale, "y": y}
    if tarnish:
        h["tarnish"] = tarnish
    heroes.append(h)


def chap(at, until, label, n=None):
    c = {"at": at, "until": until, "label": label}
    if n:
        c["n"] = n
    chapters.append(c)


def tag(at, until, text, tone="oro"):
    tags.append({"at": at, "until": until, "text": text, "tone": tone})
    sfx.append({"t": at, "src": "paco/sfx/pop_1.wav", "vol": 0.28})


def wid(**k):
    widgets.append(k)
    sfx.append({"t": k["at"], "src": "paco/sfx/pop_1.wav", "vol": 0.25})


keywords = []
meter = None

if G == "g1":
    keywords = ["negra", "azufre", "ph", "sudoracion", "humedad", "perfumes", "cosmeticos", ".925", "calidad", "brillo", "negocio"]
    end = DUR
    t_negra = A("negra")
    # La MISMA cadena: brilla → se ennegrece → (CTA) vuelve a brillar.
    tar = [[0, 0], [t_negra - 0.2, 0], [E("negra") + 0.6, 0.85], [S(1), 0.3], [A("oscurecimiento"), 0.3], [E("ambiente.") , 0.85],
           [S(6), 0.9], [A("brillo"), 0.9], [E("brillo") + 0.9, 0.0], [end, 0.0]]
    hero("cadena", 0, end, tar)
    meter = {"at": 0.3, "until": SE(5) + 0.1}
    wid(type="sello", at=A("mala"), until=S(1) - 0.1, text="¿MALA CALIDAD?")
    chap(S(1), SE(1), "EL AZUFRE", "1")
    wid(type="particulas", at=A("azufre"), until=SE(1))
    tag(A("ambiente."), SE(1), "AZUFRE EN EL AMBIENTE")
    chap(S(2), SE(2), "LO ACELERAN", "2")
    wid(type="iconos", at=A("ph"), until=SE(2), items=[
        {"icon": "ph", "label": "pH", "at": A("ph")}, {"icon": "sudor", "label": "SUDOR", "at": A("sudoración,")},
        {"icon": "gota", "label": "HUMEDAD", "at": A("humedad,")}, {"icon": "perfume", "label": "PERFUMES", "at": A("perfumes")},
        {"icon": "crema", "label": "COSMÉTICOS", "at": A("cosméticos")}])
    chap(S(3), SE(3), "CADA PIEL ES DISTINTA", "3")
    wid(type="iconos", at=S(3), until=SE(3), items=[
        {"icon": "persona", "label": "PERSONA A", "at": A("persona")}, {"icon": "persona", "label": "PERSONA B", "at": A("otra.")}])
    tag(A("rápido"), SE(3), "MÁS RÁPIDO EN UNAS PERSONAS", "plata")
    chap(S(4), SE(4), "INCLUSO LA .925", "4")
    wid(type="moneda", at=A(".925"), until=SE(4), text=".925")
    chap(S(5), SE(5), "PARA TU NEGOCIO", "5")
    wid(type="iconos", at=S(5), until=A("explicarles") - 0.1, items=[
        {"icon": "negocio", "label": "TU NEGOCIO", "at": A("negocio")}, {"icon": "persona", "label": "TUS CLIENTES", "at": A("clientes")}])
    wid(type="sello", at=A("explicarles"), until=SE(5), text="MALA CALIDAD", tachar=A("necesariamente"))
    tag(A("necesariamente"), SE(5), "NO SIGNIFICA MALA CALIDAD")
    tag(A("brillo"), A("síguenos"), "BRILLO QUE DURA MÁS", "plata")
    sfx.append({"t": A("brillo"), "src": "paco/sfx/brillo_1.wav", "vol": 0.45})
    wid(type="cierre", at=A("síguenos") - 0.1, until=end + 1, follow="SÍGUENOS", web="joyeriapaco.com")

elif G == "g2":
    keywords = ["brillo", "cinco", "perfumes", "piscina", "cloro", "seco", "humedad", "separado", "abrasivas", "confianza"]
    end = DUR
    hero("anillo", 0, S(1), scale=0.9, y=380)
    wid(type="numero", at=A("cinco"), until=S(1) - 0.05, n="5", text="CONSEJOS")
    cards = [
        (1, "perfume", "PERFUME PRIMERO", "la joyería, al final", False, "cadena"),
        (2, "piscina", "SIN JOYERÍA EN LA PISCINA", "el cloro afecta la plata", True, "anillo"),
        (3, "seco", "EN UN LUGAR SECO", "lejos de la humedad", False, "cadena"),
        (4, "estuche", "CADA PIEZA POR SEPARADO", "sin rayones ni enredos", False, "anillo"),
        (5, "limpieza", "PRODUCTOS ADECUADOS", "nada abrasivo", False, "cadena"),
    ]
    for (n, icon, good, bad, x, kind) in cards:
        i = n  # frase n = consejo n
        hero(kind, S(i), S(i + 1), scale=0.78, y=440)
        chap(S(i), SE(i), f"CONSEJO", str(n))
        wid(type="consejo", at=S(i) + 0.35, until=SE(i), n=n, icon=icon, good=good, bad=bad, x=x)
    hero("cadena", S(6), S(7), scale=0.82, y=420)
    chap(S(6), SE(6), "PARA TU NEGOCIO")
    wid(type="iconos", at=S(6), until=SE(6), items=[
        {"icon": "negocio", "label": "TU NEGOCIO", "at": A("venta")}, {"icon": "persona", "label": "TUS CLIENTES", "at": A("clientes")}])
    tag(A("confianza"), SE(6), "MÁS CONFIANZA")
    hero("anillo", S(7), end, scale=0.9, y=380)
    tag(A("guarda", after=S(7)), A("sigue", after=S(7)) - 0.1, "GUÁRDALO Y COMPÁRTELO")
    wid(type="cierre", at=A("sigue", after=S(7)) - 0.1, until=end + 1, follow="SÍGUENOS", web="joyeriapaco.com")

elif G == "g3":
    keywords = [".925", "92.5%", "7.5%", "cobre", "100%", "blando", "resistencia", "durabilidad", "estándares", "mayoreo"]
    end = DUR
    hero("anillo", 0, S(3), scale=1.0, y=300)
    wid(type="moneda", at=A(".925"), until=S(1) - 0.05, text=".925")
    chap(S(1), SE(1), "¿QUÉ SIGNIFICA?")
    wid(type="barra", at=A("92.5 %"), until=SE(1), a=92.5, la="92.5 % PLATA", b=7.5, bAt=A("7.5 %"), lb="7.5 % COBRE U OTROS METALES")
    wid(type="numero", at=A("100 %"), until=SE(2), n="100%", text="¿PURA?")
    hero("cadena", S(3), S(5), scale=0.78, y=440)
    chap(S(3), A("ideal"), "PLATA PURA VS .925")
    wid(type="doblar", at=A("blando,"), until=A("ideal") - 0.05, strongAt=A("combinarla"))
    tag(A("resistencia"), A("ideal") - 0.05, "MÁS RESISTENCIA Y DURABILIDAD")
    wid(type="productos", at=A("ideal"), until=SE(4), items=[
        {"img": "paco/marca/cat_Cadenas.jpg", "label": "CADENAS", "at": A("cadenas,")},
        {"img": "paco/marca/cat_Pulsos.jpg", "label": "PULSERAS", "at": A("pulseras,")},
        {"img": "paco/marca/cat_Aretes.jpg", "label": "ARETES", "at": A("aretes")},
        {"img": "paco/marca/cat_Collares.jpg", "label": "COLLARES", "at": A("accesorios.")}])
    hero("anillo", S(5), end, scale=0.9, y=380)
    chap(S(5), SE(5), "UN ESTÁNDAR RECONOCIDO")
    tag(A("estándares"), SE(5), "PLATA .925")
    chap(S(6), SE(6), "PARA TU NEGOCIO")
    wid(type="iconos", at=S(6), until=SE(6), items=[
        {"icon": "negocio", "label": "VALOR", "at": A("valor")}, {"icon": "persona", "label": "ASESORÍA", "at": A("asesoría")}])
    tag(A("mayoreo."), A("descubre") - 0.1, "PLATA AL MAYOREO")
    wid(type="cierre", at=A("descubre") - 0.1, until=end + 1, follow="SÍGUENOS", web="joyeriapaco.com")

for g in glints:
    sfx.append({"t": max(0, g - 0.05), "src": "paco/sfx/whoosh_1.wav", "vol": 0.32})
cierre = [w for w in widgets if w["type"] == "cierre"]
if cierre:
    sfx.append({"t": cierre[0]["at"] + 0.4, "src": "paco/sfx/ding_1.wav", "vol": 0.35})

props = {"voz": VOZ, "duration": round(DUR + 1.2, 2), "words": W, "keywords": keywords, "heroes": heroes, "widgets": widgets,
         "chapters": chapters, "tags": tags, "glints": glints, "sfx": sfx}
if meter:
    props["meter"] = meter
json.dump(props, open(OUT, "w"), ensure_ascii=False, indent=1)
print(f"{G}: {DUR:.1f}s, {len(heroes)} piezas, {len(widgets)} widgets, {len(chapters)} capítulos, {len(tags)} etiquetas, {len(sfx)} sfx")
