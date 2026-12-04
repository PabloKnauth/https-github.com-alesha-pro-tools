"""Ilumina zonas de la toma (patio, sala, cochera…) con una luz tenue que sigue el movimiento de la cámara.
Uso: python3 zonas.py entrada.mov zonas.json salida.mov
zonas.json: [{"t0": 12.4, "t1": 14.6, "tk": 13.0, "poly": [[x,y],...] (0-1, en el cuadro tk),
              "color": "#FFE7B8", "fuerza": 0.30, "borde": 0.55}]
Seguimiento: puntos dentro de la zona (ampliada) con Lucas-Kanade desde tk hacia delante y hacia atrás; homografía RANSAC
cuadro a cuadro (o afín si hay pocos puntos). Luz: "trama" (screen) del color con bordes difuminados + filo luminoso fino,
entrada con barrido de izquierda a derecha (0,35 s) y salida en fundido (0,3 s). Fuera de las zonas la imagen no se toca (bit a bit
salvo la recompresión CRF 6).
"""
import json, subprocess, sys
import numpy as np, cv2

src, zf, out = sys.argv[1:4]
Z = json.load(open(zf))
pr = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                "stream=width,height,r_frame_rate,nb_frames", "-of", "json", src], capture_output=True, text=True).stdout)["streams"][0]
W, H = pr["width"], pr["height"]; num, den = map(int, pr["r_frame_rate"].split("/")); FPS = num / den


def frames():
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", src, "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE)
    n = W * H * 3
    while True:
        b = p.stdout.read(n)
        if len(b) < n: break
        yield np.frombuffer(b, np.uint8).reshape(H, W, 3)


# 1) cargar en gris (a media resolución) solo los cuadros que hacen falta
need = set()
for z in Z:
    for f in range(int(z["t0"] * FPS) - 1, int(z["t1"] * FPS) + 2): need.add(f)
G = {}; S = 0.5
for i, fr in enumerate(frames()):
    if i in need: G[i] = cv2.cvtColor(cv2.resize(fr, None, fx=S, fy=S, interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY)
NF = i + 1


def track(z):
    """Polígono (px a resolución completa) por cuadro."""
    f0, f1, fk = int(z["t0"] * FPS), min(NF - 1, int(z["t1"] * FPS)), int(z["tk"] * FPS)
    P0 = np.array(z["poly"], np.float32) * [W, H]
    polys = {fk: P0.copy()}
    for step, rng in ((1, range(fk + 1, f1 + 1)), (-1, range(fk - 1, f0 - 1, -1))):
        P = P0.copy(); prev = fk
        for f in rng:
            a, b = G[prev], G[f]
            m = np.zeros_like(a); c = P.mean(0)
            big = (P - c) * 1.6 + c  # zona ampliada: más textura alrededor (muros, zoclos)
            cv2.fillPoly(m, [np.int32(big * S)], 255)
            pts = cv2.goodFeaturesToTrack(a, 400, 0.01, 6, mask=m)
            if pts is None or len(pts) < 8:
                pts = cv2.goodFeaturesToTrack(a, 400, 0.01, 6)
            nx, st, _ = cv2.calcOpticalFlowPyrLK(a, b, pts, None, winSize=(21, 21), maxLevel=3)
            bk, st2, _ = cv2.calcOpticalFlowPyrLK(b, a, nx, None, winSize=(21, 21), maxLevel=3)
            ok = (st[:, 0] == 1) & (st2[:, 0] == 1) & (np.linalg.norm(bk - pts, axis=2)[:, 0] < 1.0)
            p0, p1 = pts[ok][:, 0] / S, nx[ok][:, 0] / S
            if len(p0) >= 6:
                A, inl = cv2.estimateAffine2D(p0, p1, method=cv2.RANSAC, ransacReprojThreshold=3.0)
                if A is not None:
                    Q = (P @ A[:, :2].T) + A[:, 2]
                    ar = lambda X: abs(cv2.contourArea(np.float32(X)))
                    if 0.8 < ar(Q) / max(ar(P), 1) < 1.25: P = Q   # cordura: sin saltos bruscos de escala
            polys[f] = P.copy(); prev = f
    return polys


def por_color(z):
    """Zonas por color (pasto, agua): máscara HSV por cuadro en la ventana de tiempo, sin seguimiento."""
    return {f: None for f in range(int(z["t0"] * FPS), min(NF - 1, int(z["t1"] * FPS)) + 1)}


T = [(z, por_color(z) if "hsv" in z else track(z)) for z in Z]
print("seguimiento listo:", len(T), "zonas", flush=True)
json.dump([{str(f): (None if P is None else np.round(P / [W, H], 3).tolist()) for f, P in sorted(p.items())} for _, p in T],
          open(out + ".polys.json", "w"))
if len(sys.argv) > 4 and sys.argv[4] == "--solo-seguir": raise SystemExit


def hexrgb(h):
    h = h.lstrip("#"); return np.array([int(h[4:6], 16), int(h[2:4], 16), int(h[0:2], 16)], np.float32)  # BGR


def ease(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)


enc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", pr["r_frame_rate"],
                        "-i", "-", "-i", src, "-map", "0:v", "-map", "1:a?", "-c:v", "libx264", "-crf", "6", "-preset", "slow",
                        "-pix_fmt", "yuv420p", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
                        "-c:a", "copy", out], stdin=subprocess.PIPE)
xs = np.linspace(0, 1, W, dtype=np.float32)[None, :]
for i, fr in enumerate(frames()):
    t = i / FPS; img = None
    for z, polys in T:
        if i not in polys: continue
        if img is None: img = fr.astype(np.float32)
        dur_in, dur_out = z.get("entra", 0.35), z.get("sale", 0.3)
        k_in = (t - z["t0"]) / dur_in; k_out = ease((z["t1"] - t) / dur_out)
        if "hsv" in z:
            lo, hi = z["hsv"]
            m = cv2.inRange(cv2.cvtColor(fr, cv2.COLOR_BGR2HSV), np.array(lo, np.uint8), np.array(hi, np.uint8))
            k9 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15))
            m = cv2.morphologyEx(cv2.morphologyEx(m, cv2.MORPH_OPEN, k9), cv2.MORPH_CLOSE, k9)
            if z.get("sin_cielo"):  # el cielo azul también pasa el filtro: fuera manchas que tocan el borde superior o están arriba
                nl, lab, st, cen = cv2.connectedComponentsWithStats(m)
                for c in range(1, nl):
                    if st[c, cv2.CC_STAT_TOP] <= 2 or cen[c][1] < z.get("cielo_y", 0.45) * H:
                        m[lab == c] = 0
        else:
            m = np.zeros((H, W), np.uint8); cv2.fillPoly(m, [np.int32(polys[i])], 255, lineType=cv2.LINE_AA)
        for x0, y0, x1, y1 in z.get("excluir", []):
            m[int(y0 * H):int(y1 * H), int(x0 * W):int(x1 * W)] = 0
        ed = cv2.morphologyEx(m, cv2.MORPH_GRADIENT, np.ones((5, 5), np.uint8))
        bl = max(9, int(0.02 * W)) | 1
        mf = cv2.GaussianBlur(m, (bl, bl), 0).astype(np.float32) / 255
        ef = cv2.GaussianBlur(ed, (7, 7), 0).astype(np.float32) / 255
        # barrido de entrada: frente suave de izquierda a derecha
        sweep = ease((k_in * 1.25 - xs) / 0.25) if k_in < 1 else 1.0
        dt = cv2.distanceTransform((m > 127).astype(np.uint8), cv2.DIST_L2, 5)
        dn = np.sqrt(dt / max(float(dt.max()), 1.0))
        a = (mf * (0.45 + 0.55 * dn) * z.get("fuerza", 0.35) + ef * z.get("borde", 0.45)) * sweep * k_out
        tint = hexrgb(z.get("color", "#FFD27A")) / 255.0
        luz = ((255 - img) * 0.55 + 45) * tint                  # sube más donde está oscuro, nunca quema
        img = img + luz * a[..., None]
    enc.stdin.write((fr if img is None else np.clip(img + 0.5, 0, 255).astype(np.uint8)).tobytes())
enc.stdin.close(); enc.wait()
print(out, NF, "cuadros")
