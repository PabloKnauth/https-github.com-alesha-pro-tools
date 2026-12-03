"""Identifica la tipografía de los subtítulos: renderiza fuentes candidatas (fontsource, gratis) con el mismo texto y
la compara con el recorte real (proporción ancho/alto, grosor del trazo y forma de las letras alineadas).
Uso: python3 fuente.py recorte.png "TEXTO EXACTO" [--candidatas anton,montserrat:900,...] [--top 5]
     o desde Python: identificar(rgb_crop, texto) -> [(id, peso, puntuación, detalle)]
Las fuentes se bajan con `npm pack @fontsource/<id>` a ~/.cache/replica/fonts (solo se leen los .woff con PIL).
"""
import argparse, glob, os, subprocess, tarfile
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont
from comun import CACHE

# fuentes típicas de subtítulos y títulos de reels (id fontsource, pesos)
CANDIDATAS = [("anton", [400]), ("bebas-neue", [400]), ("oswald", [600, 700]), ("montserrat", [700, 800, 900]),
              ("poppins", [700, 800, 900]), ("inter", [800, 900]), ("archivo-black", [400]), ("archivo", [800, 900]),
              ("roboto", [700, 900]), ("open-sans", [800]), ("rubik", [700, 800, 900]), ("barlow", [800, 900]),
              ("barlow-condensed", [700, 800]), ("league-spartan", [800, 900]), ("outfit", [800, 900]), ("figtree", [800, 900]),
              ("lilita-one", [400]), ("luckiest-guy", [400]), ("bangers", [400]), ("titan-one", [400]), ("passion-one", [400, 700]),
              ("paytone-one", [400]), ("russo-one", [400]), ("fjalla-one", [400]), ("teko", [600, 700]), ("dela-gothic-one", [400]),
              ("permanent-marker", [400]), ("caveat", [700]), ("kanit", [800, 900]), ("lexend", [800, 900]), ("nunito", [900]),
              ("league-gothic", [400]), ("staatliches", [400]), ("black-han-sans", [400]), ("dm-sans", [800, 900]),
              ("plus-jakarta-sans", [800]), ("sora", [800]), ("manrope", [800]), ("jost", [700, 800, 900])]
FDIR = os.path.join(CACHE, "fonts")
LOCAL = os.path.join(os.path.dirname(__file__), "..", "..", "..", "..", "mi-reel", "node_modules", "@fontsource")


def archivo_fuente(fid, peso):
    for base in (os.path.join(LOCAL, fid, "files"), os.path.join(FDIR, fid, "package", "files")):
        p = os.path.join(base, f"{fid}-latin-{peso}-normal.woff")
        if os.path.exists(p): return p
    d = os.path.join(FDIR, fid)
    if not os.path.exists(os.path.join(d, "package")):
        os.makedirs(d, exist_ok=True)
        r = subprocess.run(["npm", "pack", f"@fontsource/{fid}", "--silent"], cwd=d, capture_output=True, text=True)
        tgz = glob.glob(os.path.join(d, "*.tgz"))
        if r.returncode or not tgz: return None
        with tarfile.open(tgz[0]) as t:  # solo los .woff latinos (datos, nada ejecutable)
            ms = [m for m in t.getmembers() if m.isfile() and m.name.startswith("package/files/") and "-latin-" in m.name and m.name.endswith(".woff")]
            t.extractall(d, members=ms, filter="data")
        os.remove(tgz[0])
    p = os.path.join(d, "package", "files", f"{fid}-latin-{peso}-normal.woff")
    return p if os.path.exists(p) else None


def mascara_texto(rgb, colores=None):
    """Letras del recorte. Con `colores` (relleno/resaltado medidos por subtitulos.py) usa esos colores; si no, los grupos
    de color que casi no aparecen en el borde del recorte (las letras están dentro, el fondo llega al borde)."""
    px = rgb.astype(np.float32)
    if colores:
        cs = [np.array([int(c[i:i + 2], 16) for i in (1, 3, 5)], np.float32) for c in colores]
    else:
        from comun import kmeans
        C, P = kmeans(px, 6)
        bd = np.concatenate([px[:3].reshape(-1, 3), px[-3:].reshape(-1, 3), px[:, :3].reshape(-1, 3), px[:, -3:].reshape(-1, 3)])
        cs = [c for c, p in zip(C, P) if p > 0.03 and (np.linalg.norm(bd - c, axis=1) < 30).mean() < 0.02]
    if not cs: return np.zeros(rgb.shape[:2], bool)
    m = np.zeros(rgb.shape[:2], bool)
    for c in cs: m |= np.linalg.norm(px - c, axis=2) < 48
    m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_OPEN, np.ones((2, 2), np.uint8)) > 0
    return letras(m)


def letras(m):
    """Deja solo componentes con forma de letra: no tocan el borde, altura parecida a la mediana y alineadas en la fila."""
    n, lab, st, cen = cv2.connectedComponentsWithStats(m.astype(np.uint8), 8)
    H, W = m.shape
    comp = [i for i in range(1, n) if st[i, 4] > 20 and st[i, 0] > 0 and st[i, 1] > 0 and
            st[i, 0] + st[i, 2] < W and st[i, 1] + st[i, 3] < H and st[i, 3] > 0.2 * H]
    if not comp: return m
    hm = np.median([st[i, 3] for i in comp])
    comp = [i for i in comp if 0.55 * hm < st[i, 3] < 1.35 * hm]
    if not comp: return m
    ym = np.median([st[i, 1] + st[i, 3] for i in comp])  # línea base
    comp = [i for i in comp if abs(st[i, 1] + st[i, 3] - ym) < 0.25 * hm]
    return np.isin(lab, comp)


def recortar(m):
    ys, xs = np.where(m)
    if len(ys) < 10: return None
    return m[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


def render(fpath, texto, alto=96, esp=0):
    F = ImageFont.truetype(fpath, alto * 2)
    W = int(F.getlength(texto) + len(texto) * esp * 2 + alto * 4)
    im = Image.new("L", (W, alto * 4), 0); d = ImageDraw.Draw(im)
    x = alto
    for ch in texto:
        d.text((x, alto), ch, font=F, fill=255); x += F.getlength(ch) + esp * 2
    return np.array(im) > 127


def rasgos(m):
    """proporción ancho/alto, densidad de tinta y perfil de columnas normalizado."""
    h, w = m.shape
    prof = m.mean(0)
    prof = np.interp(np.linspace(0, w - 1, 200), np.arange(w), prof)
    rows = np.interp(np.linspace(0, h - 1, 40), np.arange(h), m.mean(1))
    return w / h, m.mean(), prof, rows


def comparar(mr, mc):
    ar, dr, pr, rr = rasgos(mr); ac, dc, pc, rc = rasgos(mc)
    # forma alineada: ambos a 48 px de alto y el ancho del real
    H = 48; W = max(8, int(round(ar * H)))
    a = cv2.resize(mr.astype(np.uint8), (W, H), interpolation=cv2.INTER_AREA) > 0
    b = cv2.resize(mc.astype(np.uint8), (W, H), interpolation=cv2.INTER_AREA) > 0
    iou = (a & b).sum() / max(1, (a | b).sum())
    cp = float(np.corrcoef(pr, pc)[0, 1]); cr = float(np.corrcoef(rr, rc)[0, 1])
    s = iou + 0.35 * cp + 0.25 * cr - 1.6 * abs(np.log(ar / ac)) - 2.0 * abs(dr - dc)
    return float(s), {"iou": round(float(iou), 3), "perfil": round(cp, 3), "filas": round(cr, 3),
                      "proporcion_real": round(ar, 2), "proporcion_fuente": round(ac, 2), "tinta_real": round(float(dr), 3), "tinta_fuente": round(float(dc), 3)}


def identificar(rgb, texto, candidatas=None, top=5, colores=None):
    mr = recortar(mascara_texto(rgb, colores))
    if mr is None: return []
    texto = texto.strip()
    res = []
    for fid, pesos in candidatas or CANDIDATAS:
        for p in pesos:
            fp = archivo_fuente(fid, p)
            if not fp: continue
            try: mc = recortar(render(fp, texto))
            except OSError: continue
            if mc is None: continue
            best = None
            for esp in (0, 1, 2, 4):  # espaciado entre letras
                mc2 = recortar(render(fp, texto, esp=esp)) if esp else mc
                sc, det = comparar(mr, mc2)
                if best is None or sc > best[0]: best = (sc, dict(det, espaciado_rel=esp / 96, alto_tinta_px=int(mr.shape[0])))
            res.append((fid, p, round(best[0], 3), best[1]))
    res.sort(key=lambda r: -r[2])
    return res[:top]


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("recorte"); ap.add_argument("texto")
    ap.add_argument("--candidatas"); ap.add_argument("--top", type=int, default=5)
    ap.add_argument("--colores", help="colores de las letras, p. ej. '#fcf2e4,#fbc63f'")
    a = ap.parse_args()
    cand = None
    if a.candidatas:
        cand = [(c.split(":")[0], [int(c.split(":")[1])] if ":" in c else [400, 700, 900]) for c in a.candidatas.split(",")]
    rgb = cv2.cvtColor(cv2.imread(a.recorte), cv2.COLOR_BGR2RGB)
    for r in identificar(rgb, a.texto, cand, a.top, a.colores.split(',') if a.colores else None): print(r)
