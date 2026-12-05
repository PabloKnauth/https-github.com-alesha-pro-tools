"""Luz de zonas integrada al piso (v2, pedido del cliente: "que se vea mejor integrada").
Uso: python3 zonas_suelo.py entrada.mov zonas.json salida.mov [--previa]
Usa el seguimiento que ya guardó zonas.py (<salida_de_zonas>.polys.json; ruta en zonas.json -> "polys" o argumento --polys F).
Diferencias con zonas.py:
- La forma NO es el polígono dibujado: el polígono seguido solo marca la región de interés (ampliada). Dentro, la luz cubre
  los píxeles que tienen el color del piso (Lab, referencia tomada del centro de la zona) y están conectados a él, cortando en
  bordes fuertes (zoclos, escalones, mano). Así la luz termina donde termina el piso.
- Sin filo dibujado: brillo interior suave (cae con la distancia al borde) + charco de luz que se desvanece hacia el borde de
  la región (no corta en línea recta).
- Entrada: barrido de luz que recorre el piso de lejos a cerca; salida en fundido. Máscara suavizada en el tiempo (sin temblor).
- Zonas "hsv" (pasto, agua): misma máscara por color, sin manchas chicas, con suavizado temporal.
"""
import json, subprocess, sys
import numpy as np, cv2

src, zf, out = sys.argv[1:4]
PREV = "--previa" in sys.argv
Z = json.load(open(zf))
PJ = sys.argv[sys.argv.index("--polys") + 1] if "--polys" in sys.argv else None
POL = json.load(open(PJ)) if PJ else [None] * len(Z)
pr = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                "stream=width,height,r_frame_rate", "-of", "json", src], capture_output=True, text=True).stdout)["streams"][0]
W, H = pr["width"], pr["height"]; num, den = map(int, pr["r_frame_rate"].split("/")); FPS = num / den
S = 0.5; w, h = int(W * S), int(H * S)


def ease(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)


def hexrgb(c):
    c = c.lstrip("#"); return np.array([int(c[4:6], 16), int(c[2:4], 16), int(c[0:2], 16)], np.float32)


def roi_poly(zi, f):
    p = POL[zi].get(str(f)) if POL[zi] else None
    return None if p is None else np.array(p, np.float32) * [w, h]


def mascara_piso(lab, sm, P, z, ref):
    """Máscara (0-255, media resolución): la zona seguida menos lo que se interpone (mano, objetos, sombras duras).
    (Probado: en interiores el piso y los muros blancos tienen casi el mismo color, así que el color NO sirve para la forma;
    la forma la da el polígono seguido y el color solo quita oclusiones.)"""
    m = np.zeros((h, w), np.uint8); cv2.fillPoly(m, [np.int32(P)], 255, lineType=cv2.LINE_AA)
    c = P.mean(0); core = np.zeros((h, w), np.uint8); cv2.fillPoly(core, [np.int32((P - c) * 0.45 + c)], 255)
    L, A, B = [lab[..., k].astype(np.float32) for k in range(3)]
    if ref is None:
        sel = core > 0; ref = np.array([np.median(L[sel]), np.median(A[sel]), np.median(B[sel])])
    dab = np.sqrt(((A - ref[1]) ** 2 + (B - ref[2]) ** 2)) / z.get("tol_ab", 9)
    occ = ((dab > 1) | (L < ref[0] - z.get("tol_oscuro", 55))).astype(np.uint8) * 255
    occ = cv2.morphologyEx(occ, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    n, lb, st_, _ = cv2.connectedComponentsWithStats(occ, 8)          # solo manchas grandes (mano, objetos), no juntas ni motas
    big = np.zeros(n, bool); big[1:] = st_[1:, cv2.CC_STAT_AREA] > 0.004 * w * h
    occ = cv2.dilate((big[lb] * 255).astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13)))
    m[occ > 0] = 0
    sel = (m > 0) & (core > 0)
    if sel.sum() > 200: ref = 0.9 * ref + 0.1 * np.array([np.median(L[sel]), np.median(A[sel]), np.median(B[sel])])
    return m, ref, None


def mascara_color(bgr_s, z):
    lo, hi = z["hsv"]
    m = cv2.inRange(cv2.cvtColor(bgr_s, cv2.COLOR_BGR2HSV), np.array(lo, np.uint8), np.array(hi, np.uint8))
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))
    m = cv2.morphologyEx(cv2.morphologyEx(m, cv2.MORPH_OPEN, k), cv2.MORPH_CLOSE, k)
    n, lab_, st, cen = cv2.connectedComponentsWithStats(m, 8)
    for c in range(1, n):
        if st[c, cv2.CC_STAT_AREA] < 0.01 * w * h or (z.get("sin_cielo") and cen[c][1] < z.get("cielo_y", 0.45) * h): m[lab_ == c] = 0
    return m


def frames():
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", src, "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE)
    n = W * H * 3
    while True:
        b = p.stdout.read(n)
        if len(b) < n: break
        yield np.frombuffer(b, np.uint8).reshape(H, W, 3)


rng = [(int(z["t0"] * FPS), int(z["t1"] * FPS)) for z in Z]
if PREV:
    enc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W // 2}x{H // 2}", "-r", pr["r_frame_rate"],
                            "-i", "-", "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
else:
    enc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", pr["r_frame_rate"],
                            "-i", "-", "-i", src, "-map", "0:v", "-map", "1:a?", "-c:v", "libx264", "-crf", "6", "-preset", "slow",
                            "-pix_fmt", "yuv420p", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
                            "-c:a", "copy", out], stdin=subprocess.PIPE)
st = [{"m": None, "ref": None, "bb": None} for _ in Z]
for i, fr in enumerate(frames()):
    t = i / FPS; img = None
    for zi, z in enumerate(Z):
        f0, f1 = rng[zi]
        if not (f0 <= i <= f1): continue
        sm_bgr = cv2.resize(fr, (w, h), interpolation=cv2.INTER_AREA)
        if "hsv" in z:
            m = mascara_color(sm_bgr, z); roi = None
        else:
            P = roi_poly(zi, i)
            if P is None: continue
            lab = cv2.cvtColor(cv2.GaussianBlur(sm_bgr, (5, 5), 0), cv2.COLOR_BGR2LAB)
            m, st[zi]["ref"], roi = mascara_piso(lab, cv2.cvtColor(sm_bgr, cv2.COLOR_BGR2GRAY), P, z, st[zi]["ref"])
        for x0, y0, x1, y1 in z.get("excluir", []):
            m[int(y0 * h):int(y1 * h), int(x0 * w):int(x1 * w)] = 0
        mf = m.astype(np.float32) / 255
        prev = st[zi]["m"]
        mf = mf if prev is None else 0.55 * prev + 0.45 * mf       # suavizado temporal
        st[zi]["m"] = mf
        dt_in = cv2.distanceTransform((mf > 0.5).astype(np.uint8), cv2.DIST_L2, 5)
        soft = cv2.GaussianBlur(mf, (0, 0), 2.0) * ease(dt_in / (z.get("difuso", 0.035) * w))   # borde difuminado hacia dentro, sin filo
        if roi is not None:                                          # charco: se apaga suave hacia el borde de la región
            rf = cv2.GaussianBlur(roi.astype(np.float32) / 255, (0, 0), z.get("difuso", 0.06) * w)
            soft *= np.clip(rf * 1.6 - 0.25, 0, 1)
        dt = cv2.distanceTransform((mf > 0.5).astype(np.uint8), cv2.DIST_L2, 5)
        glow = np.exp(-dt / (0.05 * w)) * soft                      # brillo interior pegado al borde real (zoclo)
        ys = np.where(soft.max(1) > 0.2)[0]
        a = soft * z.get("fuerza", 0.32) + glow * z.get("brillo_borde", 0.10)
        k_in = (t - z["t0"]) / z.get("entra", 0.9); k_out = ease((z["t1"] - t) / z.get("sale", 0.45))
        if len(ys) and k_in < 1.4:                                   # barrido: banda de luz de lejos (arriba) a cerca (abajo)
            y0, y1 = ys[0], ys[-1]; yc = y0 + (y1 - y0) * (k_in * 1.15 - 0.1)
            yy = np.arange(h, dtype=np.float32)[:, None]
            band = np.exp(-((yy - yc) / (0.09 * h)) ** 2) * soft
            a = a * ease(k_in * 1.4 - 0.15) + band * z.get("barrido", 0.38) * (1 - ease((k_in - 1) / 0.4))
        a = cv2.resize(a * k_out, (W, H), interpolation=cv2.INTER_LINEAR)
        if img is None: img = fr.astype(np.float32)
        tint = hexrgb(z.get("color", "#FFD27A")) / 255.0
        luz = ((255 - img) * 0.55 + 45) * tint
        img = img + luz * a[..., None]
    o = fr if img is None else np.clip(img + 0.5, 0, 255).astype(np.uint8)
    if PREV:
        if any(f0 - 6 <= i <= f1 + 6 for f0, f1 in rng): enc.stdin.write(cv2.resize(o, (W // 2, H // 2), interpolation=cv2.INTER_AREA).tobytes())
    else:
        enc.stdin.write(o.tobytes())
enc.stdin.close(); enc.wait()
print(out)
