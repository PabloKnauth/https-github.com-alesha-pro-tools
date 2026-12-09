"""Fusión de POVs: en las tomas donde se ve la cara de Omar (fuentes dadas), los subtítulos van fuera de la cara.
Uso: python3 fusion_caras.py props.json cortes.json c=0.60 x=0.27:4.4
  c=0.60      -> páginas de la fuente c con y=0.60 (debajo: Omar lejos, cara en 0,38–0,46)
  x=0.27:4.4  -> páginas de la fuente x con y=0.27 (centro) y clave a 4,4× (arriba de la cara)
  m=top0.295  -> borde superior de la página en 0,295·H (debajo del recuadro selfie de video1, como el aprobado)"""
import json, sys
pp, cp = sys.argv[1], sys.argv[2]
reglas = {k: v for k, v in (a.split("=") for a in sys.argv[3:])}
P = json.load(open(pp)); C = json.load(open(cp)); o = 0; tramos = []
E = P["estilo"]["sub"]; W, H = 1080, 1920


def alto(p):  # misma cuenta que subir_claves.alturas (y es el CENTRO de la página)
    size, ks, h = p.get("size", E["size"]), p.get("ks", E["keyScale"]), 0
    for ln in p["lines"]:
        kc = sum(len(x["text"]) + 1 for x in ln if x.get("key")) - 1
        h += (min(size * ks, E.get("keyMaxW", E["maxW"]) * W / max(1, kc * E["keyFit"])) if kc > 0 else size) * E["lineH"]
    return h


for k, a, b, *_ in C["piezas"]: tramos.append((k, o, o + b - a)); o += b - a
n = 0
for p in P["pages"]:
    mid = (p["t0"] + p["t1"]) / 2
    k = next((k for k, t0, t1 in tramos if t0 <= mid < t1), None)
    if k in reglas:
        y, *ks = reglas[k].split(":"); n += 1
        if ks: p["ks"] = float(ks[0])
        p["y"] = round(float(y[3:]) + alto(p) / 2 / H, 4) if y.startswith("top") else float(y)
        p.pop("ady", None)
json.dump(P, open(pp, "w")); print(f"{n} páginas acomodadas fuera de la cara")
