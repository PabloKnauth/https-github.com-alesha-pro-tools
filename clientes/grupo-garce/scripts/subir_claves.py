"""Acomoda los subtítulos para que NUNCA tapen la cara y la palabra clave se lea completa encima de la cabeza (pedidos del cliente).
Uso: python3 subir_claves.py props.json persona.webm [margen_px=14] [arriba_min=0.035] [--ancho-max]
Mide en el matte (alfa de la persona, con el zoom de cámara de cada instante) la cabeza: punto más alto y ancho, y de ahí la caja
de la cara (alto ≈ 1,45 × ancho de la cabeza). Por página (unión de todos sus cuadros):
- con clave: lo de antes + la clave terminan encima de la cabeza (si no cabe, la clave se reduce, `ks`, mín. 2,6×); los renglones
  de después se bajan (`ady`) por debajo de la barbilla si tocarían la cara.
- sin clave: si el bloque toca la cara, se baja al pecho (o se sube encima de la cabeza si abajo no cabe).
Escribe props.json en su lugar e imprime cada página movida.
"""
import json, subprocess, sys
import numpy as np

# --ancho-max: ancho de cabeza = máximo en más renglones (copete/peinado alto: la mediana de la punta da una cara corta; Yahir)
ANCHO_MAX = "--ancho-max" in sys.argv; sys.argv = [a for a in sys.argv if a != "--ancho-max"]
# --haar clip.mp4: además detecta la cara (Haar) en el clip y usa la barbilla más baja; el matte puede tomar como "cabeza" una gorra
# de un estante (Yahir, toma abierta: el texto quedó sobre los ojos)
HAAR = None
if "--haar" in sys.argv:
    k = sys.argv.index("--haar"); HAAR = sys.argv[k + 1]; del sys.argv[k:k + 2]
pp, matte = sys.argv[1], sys.argv[2]
MG = float(sys.argv[3]) if len(sys.argv) > 3 else 14
TOP = float(sys.argv[4]) if len(sys.argv) > 4 else 0.035
P = json.load(open(pp)); E = P["estilo"]["sub"]; W, H = 1080, 1920
if E.get("sinCara"): print("sinCara (POV sin rostro): no se mueve nada"); sys.exit(0)  # la mano se toma como cara y sube todo
FPS, w, h = 10, 135, 240
raw = subprocess.run(["ffmpeg", "-v", "error", "-c:v", "libvpx-vp9", "-i", matte, "-vf", f"fps={FPS},scale={w}:{h}",
                      "-f", "rawvideo", "-pix_fmt", "rgba", "-"], capture_output=True).stdout
A = np.frombuffer(raw, np.uint8).reshape(-1, h, w, 4)[..., 3]  # alfa (el decodificador vp9 conserva la transparencia)


def zoom(t):
    z = [q for q in P["zooms"] if q["t"] <= t + 1e-6]
    return z[-1] if z else {"s": 1, "x": 50, "y": 50}


def cara(i):
    """(arriba, abajo) de la cabeza/cara en px de salida, o None."""
    m = A[i] > 128
    rows = np.where(m.sum(1) >= 2)[0]
    if not len(rows): return None
    r0 = rows[0]; ws = [m[r].sum() for r in range(r0 + 2, min(h, r0 + (16 if ANCHO_MAX else 9)))]
    hw = (float(np.max(ws)) if ANCHO_MAX else float(np.median(ws))) if ws else 10
    y0 = r0 / h * H; y1 = y0 + 1.45 * hw * (W / w)  # cara ≈ 1,45 × ancho de la cabeza
    z = zoom(i / FPS); oy = z["y"] / 100 * H; s = z["s"]
    return oy + (y0 - oy) * s, oy + (y1 - oy) * s


HC = {}
if HAAR:  # piel (YCrCb) dentro de la silueta: la mancha de piel más alta y grande = cara; su borde de abajo = barbilla
    import cv2
    rawc = subprocess.run(["ffmpeg", "-v", "error", "-i", HAAR, "-vf", f"fps={FPS},scale={w}:{h}", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True).stdout
    G = np.frombuffer(rawc, np.uint8).reshape(-1, h, w, 3)
    for i, g in enumerate(G[:len(A)]):
        ycc = cv2.cvtColor(g, cv2.COLOR_BGR2YCrCb)
        sk = ((ycc[..., 1] > 135) & (ycc[..., 1] < 178) & (ycc[..., 2] > 80) & (ycc[..., 2] < 130) & (A[i] > 128)).astype(np.uint8)
        sk = cv2.morphologyEx(sk, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))
        n, lb, st, _ = cv2.connectedComponentsWithStats(sk, 8)
        cs = [k for k in range(1, n) if st[k, cv2.CC_STAT_AREA] >= 12 and st[k, cv2.CC_STAT_TOP] < 0.6 * h]
        if cs:
            k = min(cs, key=lambda k: st[k, cv2.CC_STAT_TOP]); y0 = st[k, cv2.CC_STAT_TOP]; fh = st[k, cv2.CC_STAT_HEIGHT]
            HC[i] = ((y0 - 0.35 * fh) / h * H, (y0 + fh) / h * H)  # con pelo .. barbilla


def cara2(i):
    c = cara(i); hc = HC.get(i)
    if hc is None: return c
    z = zoom(i / FPS); oy = z["y"] / 100 * H; s = z["s"]; hc = (oy + (hc[0] - oy) * s, oy + (hc[1] - oy) * s)
    return hc if c is None else (min(c[0], hc[0]), max(c[1], hc[1]))


def caja(t0, t1):
    bs = [c for c in (cara2(i) for i in range(int(t0 * FPS), min(len(A), int(t1 * FPS) + 1))) if c]
    return (min(b[0] for b in bs), max(b[1] for b in bs)) if bs else None


def alturas(p, size, ks):
    hs, keyl = [], []
    for ln in p["lines"]:
        kc = sum(len(x["text"]) + 1 for x in ln if x.get("key")) - 1
        if kc > 0:
            fz = min(size * ks, E.get("keyMaxW", E["maxW"]) * W / max(1, kc * E["keyFit"])); hs.append(fz * E["lineH"]); keyl.append(True)
        else:
            hs.append(size * E["lineH"]); keyl.append(False)
    return hs, keyl


for p in P["pages"]:
    p.pop("ady", None)
    size = p.get("size", E["size"]); bx = caja(p["t0"], p["t1"])
    if not bx: continue
    ft, fb = bx; keys = [x for ln in p["lines"] for x in ln if x.get("key")]
    if keys:
        ks = E["keyScale"]
        while True:
            hs, kl = alturas(p, size, ks)
            last = max(i for i, k in enumerate(kl) if k)
            Tk = sum(hs[:last + 1]); kh = hs[last]
            if ft - MG - (Tk - kh * 0.08) >= TOP * H or ks <= 2.6: break
            ks = round(ks - 0.2, 2)
        top = max(TOP * H, ft - MG - (Tk - kh * 0.08)); T = sum(hs)
        p["y"] = round((top + T / 2) / H, 4)
        if ks != E["keyScale"]: p["ks"] = ks
        else: p.pop("ks", None)
        a0 = top + Tk  # inicio de los renglones de después
        if T > Tk and a0 < fb + MG:
            p["ady"] = round(fb + MG - a0, 1)
        print(f"{p['t0']:6.2f} cara {ft/H:.2f}-{fb/H:.2f}  y {p['y']:.3f} ks {ks} ady {p.get('ady', 0):.0f}  {' '.join(x['text'] for x in keys)}")
    else:
        T = sum(alturas(p, size, 1)[0]); y = p.get("y", E["y"]) * H
        if y + T / 2 > ft - MG and y - T / 2 < fb + MG:
            ny = fb + MG + T / 2
            if ny + T / 2 > 0.86 * H: ny = max(TOP * H + T / 2, ft - MG - T / 2)
            p["y"] = round(ny / H, 4)
            print(f"{p['t0']:6.2f} cara {ft/H:.2f}-{fb/H:.2f}  {y/H:.3f} -> {p['y']:.3f}  {' '.join(x['text'] for ln in p['lines'] for x in ln)}")
json.dump(P, open(pp, "w"))
