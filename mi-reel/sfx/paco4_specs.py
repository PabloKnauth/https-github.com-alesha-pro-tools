"""Escenas de Paco 925 v4 (plantilla src/PacoPlata4.tsx) a partir de la voz alineada (paco4_alinear.py).
  python3 -I paco4_specs.py g1|g2|g3 voz.json paco4/voz/<g>.wav props.json
Una escena por línea del guion (campo "sent"); piezas reales del catálogo en public/paco4/piezas/<handle>.png;
foto real del cliente (antes/después) en public/paco4/antes_despues.jpg. UN dato por escena como máximo."""
import json, sys, unicodedata, re

g, vj, voz, out = sys.argv[1:5]
V = json.load(open(vj, encoding="utf-8"))
W = V["words"]
COLA = 1.4
DUR = round(V["duration"] + COLA, 2)

def pz(h, **k): return {"src": f"paco4/piezas/{h}.png", **k}
def norm(s): return re.sub(r"[^a-z0-9]", "", unicodedata.normalize("NFD", s.lower()).encode("ascii", "ignore").decode())
def ini(k): return min(w["s"] for w in W if w["sent"] == k)
def pal(k, palabra):  # inicio de la primera palabra que empieza con `palabra` dentro de la línea k
    for w in W:
        if w["sent"] == k and norm(w["w"]).startswith(norm(palabra)): return w["s"]
    raise SystemExit(f"no encontré '{palabra}' en la línea {k}")

FOTO = "paco4/antes_despues.jpg"
# (línea, escena) — la escena dura hasta el inicio de la siguiente
if g == "g1":
    K = ["oxidación", "azufre", "normal", "sudor", "humedad", "perfume", "cremas", "pH", "mala", "925"]
    E = [
        (0, dict(tipo="foto", foto=FOTO, foco="antes")),
        (1, dict(tipo="pieza", piezas=[pz("anillo-corazon-almas-de-plata-plata-ley-925")])),
        (2, dict(tipo="pieza", piezas=[pz("dije-san-miguel-ovalo-plata-ley-925")], dato=dict(texto="Es normal", at=("normal", 2)))),
        (3, dict(tipo="pieza", piezas=[pz("cadena-figaro-diamantada-7mm-plata-ley-926")], dato=dict(texto="Azufre en el aire", at=("azufre", 3)))),
        (4, dict(tipo="pieza", piezas=[pz("esclava-figaro-lisa-3mm-plata-ley-925")],
                 dato=dict(texto="pH de tu piel", at=("ph", 4), cambia=[("sudor", "Sudor"), ("humedad", "Humedad"), ("perfume", "Perfume"), ("cremas", "Cremas")]))),
        (5, dict(tipo="pieza", piezas=[pz("collar-corazon-plata-ley-929")])),
        (6, dict(tipo="pieza", piezas=[pz("dije-medalla-virgen-guadalupe-plata-ley-926")], dato=dict(texto=".925", at=("925", 6), grande=True))),
        (7, dict(tipo="foto", foto=FOTO, foco="barrido", dato=dict(texto="No es mala calidad", at=("oscurezca", 7)))),
        (8, dict(tipo="cierre", piezas=[pz("anillo-zirconia-corazon-rosa-plata-ley-925"), pz("dije-gato-en-la-luna-plata-ley-925"), pz("arete-zirconia-coraazon")])),
    ]
elif g == "g2":
    K = ["alberca", "cloro", "seco", "separado", "raspe", "brillando", "925"]
    E = [
        (0, dict(tipo="foto", foto=FOTO, foco="despues")),
        (1, dict(tipo="pieza", piezas=[pz("arete-zirconia-coraazon")], dato=dict(texto="Primero perfume y crema", at=("perfume", 1)))),
        (2, dict(tipo="pieza", piezas=[pz("pulsera-zirconia-clip-dorada-plata-ley-925")], dato=dict(texto="Sin joyas en la alberca", at=("quitatelas", 2)))),
        (3, dict(tipo="pieza", piezas=[pz("cadena-argollitas-bola-2mm-plata-ley-925")], dato=dict(texto="Lugar seco", at=("seco", 3)))),
        (4, dict(tipo="pieza", piezas=[pz("anillo-mariposa-dorado-plata-ley-925", at=("cada", 4)), pz("anillo-corazon-rosa-dorado-plata-ley-925", at=("separado", 4)),
                                       pz("anillo-flor-opalo", at=("rayan", 4))], dato=dict(texto="Cada pieza por separado", at=("separado", 4)))),
        (5, dict(tipo="pieza", piezas=[pz("dije-gato-en-la-luna-plata-ley-925")], dato=dict(texto="Nada que raspe", at=("nada", 5)))),
        (6, dict(tipo="pieza", piezas=[pz("esclava-diamantada-mm-plata-ley-925"), pz("arete-mono-rosa-1")])),
        (7, dict(tipo="cierre", piezas=[pz("anillo-zirconia-plata-ley-942"), pz("collar-corazon-plata-ley-929"), pz("pulsera-colibri-dorado-plata-ley-925")])),
    ]
elif g == "g3":
    K = [".925", "925", "92.5", "%", "7.5", "cobre", "blandita", "resistente", "mayoreo"]
    E = [
        (0, dict(tipo="pieza", piezas=[pz("dije-estrella-fiusha-plata-ley-926")], dato=dict(texto=".925", at=("925", 0), grande=True))),
        (1, dict(tipo="pieza", piezas=[pz("anillo-zirconia-plata-ley-942")],
                 dato=dict(texto="92.5 % plata pura", at=("92", 1), cambia=[("75", "7.5 % otros metales"), ("cobre", "Casi siempre, cobre")]))),
        (2, dict(tipo="pieza", piezas=[pz("cadena-bolitas-1mm-plata-ley-928")])),
        (3, dict(tipo="pieza", piezas=[pz("cadena-figaro-diamantada-7mm-plata-ley-926")], dato=dict(texto="La plata pura es blandita", at=("blandita", 3)))),
        (4, dict(tipo="pieza", piezas=[pz("anillo-zirconia-corazon-rosa-plata-ley-925", at=("anillos", 4)), pz("collar-corazon-plata-ley-929", at=("cadenas", 4)),
                                       pz("pulsera-colibri-dorado-plata-ley-925", at=("pulseras", 4)), pz("arete-mono-rosa-1", at=("aretes", 4))],
                 dato=dict(texto="Más resistente", at=("resistente", 4)))),
        (5, dict(tipo="pieza", piezas=[pz("rosario-dorado-y-plateado-plata-ley-925")], dato=dict(texto="Reconocida mundialmente", at=("reconocidas", 5)))),
        (6, dict(tipo="pieza", piezas=[pz("esclava-diamantada-mm-plata-ley-925")])),
        (7, dict(tipo="pieza", piezas=[pz("anillo-mariposa-dorado-plata-ley-925"), pz("dije-medalla-virgen-guadalupe-plata-ley-926"), pz("arete-zirconia-coraazon")],
                 dato=dict(texto="Plata al mayoreo", at=("mayoreo", 7)))),
        (8, dict(tipo="cierre", piezas=[pz("anillo-corazon-almas-de-plata-plata-ley-925"), pz("dije-gato-en-la-luna-plata-ley-925"), pz("esclava-figaro-lisa-3mm-plata-ley-925")])),
    ]
else:
    raise SystemExit("g1|g2|g3")

def t_de(v):
    if isinstance(v, tuple): return round(pal(v[1], v[0]) - 0.05, 3)
    return v

scenes = []
for i, (k, d) in enumerate(E):
    s = 0.0 if i == 0 else round(ini(k) - 0.2, 3)
    e = round(ini(E[i + 1][0]) - 0.2, 3) if i + 1 < len(E) else DUR
    d = json.loads(json.dumps(d))  # copia
    for p in d.get("piezas", []):
        if "at" in p: p["at"] = t_de(tuple(p["at"]))
    if "dato" in d:
        d["dato"]["at"] = t_de(tuple(d["dato"]["at"]))
        if "cambia" in d["dato"]: d["dato"]["cambia"] = [{"t": t_de((w, k)), "texto": x} for w, x in d["dato"]["cambia"]]
    scenes.append({"s": s, "e": e, **d})

json.dump({"voz": voz, "duration": DUR, "words": W, "scenes": scenes, "keywords": K,
           "logo": "paco/marca/logo.jpg", "madera": "paco4/madera.jpg", "corte": scenes[-1]["s"]},
          open(out, "w"), ensure_ascii=False, indent=1)
print("LISTO", out, DUR, "s,", len(scenes), "escenas")
