"""Marca zonas del piso por LOSETAS completas (pedido del cliente, dic 2026: "guíate con los cuadros del suelo").
Uso: python3 zonas_losetas.py entrada.mov losetas.json salida.mov [--previa] [--debug carpeta]
losetas.json: [{"t0", "t1", "tk", "esquinas": [[x,y]x4]  (imagen en tk de las esquinas (0,0),(1,0),(0,1),(1,1) del plano de
               losetas; sacarlas con losetas.py: ajuste a las juntas), "u": [u0, u1], "v": [v0, v1]  (losetas incluidas, ambos
               extremos), "color": "#FFD27A", "fuerza": 0.42, "juntas": 0.9, "ola": 0.7, "excluir": [[x0,y0,x1,y1]]}]
Seguimiento: homografía del plano del piso cuadro a cuadro (Lucas-Kanade sobre puntos del piso + RANSAC) y, en cada cuadro,
re-ajuste fino de la cuadrícula a las juntas reales (losetas.ajustar) -> no se desliza. Suavizado temporal de las esquinas.
Dibujo: relleno de cada loseta + juntas iluminadas (siguen las juntas reales) + contorno del bloque; entra en ola de cerca a lejos.
Solo piso: se apaga donde el color no es el del piso (muros blancos, mano, escalones en sombra).
"""
import json, os, subprocess, sys
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import losetas as L

src, zf, out = sys.argv[1:4]
PREV = "--previa" in sys.argv
DBG = sys.argv[sys.argv.index("--debug") + 1] if "--debug" in sys.argv else None
Z = json.load(open(zf))
pr = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,r_frame_rate",
                                "-of", "json", src], capture_output=True, text=True).stdout)["streams"][0]
W, H = pr["width"], pr["height"]; num, den = map(int, pr["r_frame_rate"].split("/")); FPS = num / den
K9 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))


def frames():
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", src, "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE)
    n = W * H * 3
    while True:
        b = p.stdout.read(n)
        if len(b) < n: break
        yield np.frombuffer(b, np.uint8).reshape(H, W, 3)


def ease(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)


def hexrgb(c): c = c.lstrip("#"); return np.array([int(c[4:6], 16), int(c[2:4], 16), int(c[0:2], 16)], np.float32)


def proy(Hm, p):
    q = np.c_[p, np.ones(len(p))] @ Hm.T; return q[:, :2] / q[:, 2:3]


def juntas(gray):
    e = cv2.createCLAHE(4, (8, 8)).apply(gray)
    return cv2.morphologyEx(cv2.GaussianBlur(e, (3, 3), 0), cv2.MORPH_BLACKHAT, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 11))).astype(np.float32)


def region(Hm, u, v, margen=1):
    """Máscara de la región del plano (losetas u, v ampliada) en la imagen."""
    m = np.zeros((H, W), np.uint8)
    c = np.array([[u[0] - margen, v[0] - margen], [u[1] + 1 + margen, v[0] - margen], [u[1] + 1 + margen, v[1] + 1 + margen], [u[0] - margen, v[1] + 1 + margen]], float)
    # recortar al semiplano visible (delante de la cámara)
    t = np.linspace(0, 1, 30)
    pts = np.vstack([c[i] + (c[(i + 1) % 4] - c[i]) * t[:, None] for i in range(4)])
    q = np.c_[pts, np.ones(len(pts))] @ Hm.T; ok = q[:, 2] > 1e-6
    if ok.sum() < 3: return m
    pp = q[ok, :2] / q[ok, 2:3]; pp = np.clip(pp, -4 * W, 5 * H)
    cv2.fillPoly(m, [np.int32(pp)], 255)
    return m


def piso(bgr, ref, roi):
    """Región válida: roi sin la mano/piel (a* alto) ni objetos muy oscuros. (El color del piso no sirve para recortar: el fondo
    iluminado se confunde con los muros; las losetas elegidas ya están sobre el piso.)"""
    lab = cv2.cvtColor(cv2.GaussianBlur(bgr, (5, 5), 0), cv2.COLOR_BGR2LAB).astype(np.float32)
    occ = ((lab[..., 1] > ref[1] + 7) | (lab[..., 0] < ref[0] - 70)).astype(np.uint8) * 255
    occ = cv2.morphologyEx(occ, cv2.MORPH_OPEN, K9)
    n, lb, st, _ = cv2.connectedComponentsWithStats(occ, 8)
    big = np.zeros(n, bool); big[1:] = st[1:, cv2.CC_STAT_AREA] > 1500
    occ = cv2.dilate((big[lb] * 255).astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (17, 17)))
    m = roi.copy(); m[occ > 0] = 0
    return m


# ---------- 1) cuadros necesarios ----------
need = {}
for zi, z in enumerate(Z):
    for f in range(int(round(z["t0"] * FPS)), int(round(z["t1"] * FPS)) + 1): need.setdefault(f, []).append(zi)
BUF = {}
for i, fr in enumerate(frames()):
    if i in need: BUF[i] = fr.copy()
NF = i + 1

# ---------- 2) seguimiento + ajuste a las juntas ----------
TR = []
for zi, z in enumerate(Z):
    f0, f1, fk = int(round(z["t0"] * FPS)), min(NF - 1, int(round(z["t1"] * FPS))), int(round(z["tk"] * FPS))
    u, v = z["u"], z["v"]
    Hk = L.H_de_esquinas(np.float32(z["esquinas"])).astype(np.float64)
    exc = z.get("excluir", [])
    # color de referencia del piso: mediana dentro de las losetas elegidas en el cuadro clave
    lab = cv2.cvtColor(BUF[fk], cv2.COLOR_BGR2LAB).astype(np.float32)
    rk = region(Hk, u, v, 0)
    for x0, y0, x1, y1 in exc: rk[int(y0 * H):int(y1 * H), int(x0 * W):int(x1 * W)] = 0
    if z.get("muestra"):
        x0, y0, x1, y1 = z["muestra"]; ref = np.median(lab[y0:y1, x0:x1].reshape(-1, 3), 0)
    else:
        ref = np.median(lab[rk > 0], 0)
    Hs = {fk: Hk}
    for paso, rng in ((1, range(fk + 1, f1 + 1)), (-1, range(fk - 1, f0 - 1, -1))):
        Hp, prev = Hk.copy(), fk
        for f in rng:
            a = cv2.cvtColor(BUF[prev], cv2.COLOR_BGR2GRAY); b = cv2.cvtColor(BUF[f], cv2.COLOR_BGR2GRAY)
            roi = region(Hp, u, v, z.get("margen", 3))
            fm = piso(BUF[prev], ref, roi)
            for x0, y0, x1, y1 in exc: fm[int(y0 * H):int(y1 * H), int(x0 * W):int(x1 * W)] = 0
            S = 0.5
            a2, b2 = cv2.resize(a, None, fx=S, fy=S, interpolation=cv2.INTER_AREA), cv2.resize(b, None, fx=S, fy=S, interpolation=cv2.INTER_AREA)
            pts = cv2.goodFeaturesToTrack(a2, 600, 0.005, 5, mask=cv2.resize(fm, None, fx=S, fy=S, interpolation=cv2.INTER_NEAREST))
            M = np.eye(3)
            if pts is not None and len(pts) >= 10:
                nx, st, _ = cv2.calcOpticalFlowPyrLK(a2, b2, pts, None, winSize=(21, 21), maxLevel=3)
                bk, st2, _ = cv2.calcOpticalFlowPyrLK(b2, a2, nx, None, winSize=(21, 21), maxLevel=3)
                ok = (st[:, 0] == 1) & (st2[:, 0] == 1) & (np.linalg.norm(bk - pts, axis=2)[:, 0] < 0.8)
                if ok.sum() >= 10:
                    Mh, inl = cv2.findHomography(pts[ok][:, 0] / S, nx[ok][:, 0] / S, cv2.RANSAC, 2.0)
                    if Mh is not None: M = Mh
            Hp = M @ Hp
            # ajuste fino a las juntas de este cuadro (solo región cercana a las losetas elegidas, solo piso)
            fmb = piso(BUF[f], ref, region(Hp, u, v, 2))
            for x0, y0, x1, y1 in exc: fmb[int(y0 * H):int(y1 * H), int(x0 * W):int(x1 * W)] = 0
            P = proy(Hp, np.array([[0, 0], [1, 0], [0, 1], [1, 1]], float))
            ur, vr = (u[0] - 1, u[1] + 2), (v[0] - 1, v[1] + 2)
            if not z.get("rejilla", True): Hs[f] = Hp.copy(); prev = f; continue
            bh = juntas(b)
            s0 = L.puntaje(Hp, cv2.GaussianBlur(bh, (0, 0), 1.0), fmb, ur, vr)
            P2, s1 = L.ajustar(P, bh, fmb, ur=ur, vr=vr, paso=1.5, sigmas=(1.5, 1.0))
            if s1 > s0 * 1.02 and np.abs(P2 - P).max() < 25: Hp = L.H_de_esquinas(np.float32(P2)).astype(np.float64)
            Hs[f] = Hp.copy(); prev = f
            if DBG: print(f, round(s0, 2), round(s1, 2), np.round(proy(Hp, np.array([[u[0], v[0]]], float))[0]).tolist(), flush=True)
        print(f"zona {zi}: seguido {'adelante' if paso > 0 else 'atrás'}", flush=True)
    # suavizado temporal de las esquinas de la región (ventana 5)
    fs = sorted(Hs); C = np.array([proy(Hs[f], np.array([[u[0], v[0]], [u[1] + 1, v[0]], [u[0], v[1] + 1], [u[1] + 1, v[1] + 1]], float)) for f in fs])
    Cs = C.copy()
    for k in range(len(fs)):
        a_, b_ = max(0, k - 2), min(len(fs), k + 3); Cs[k] = C[a_:b_].mean(0)
    src_q = np.float32([[u[0], v[0]], [u[1] + 1, v[0]], [u[0], v[1] + 1], [u[1] + 1, v[1] + 1]])
    Hs = {f: cv2.getPerspectiveTransform(src_q, np.float32(Cs[k])).astype(np.float64) for k, f in enumerate(fs)}
    TR.append({"H": Hs, "ref": ref, "f0": f0, "f1": f1})


# ---------- 3) dibujo ----------
def capa(zi, f, bgr):
    z = Z[zi]; T = TR[zi]; Hm = T["H"][f]; u, v = z["u"], z["v"]; t = f / FPS
    ys = []
    tiles = [(i, j) for i in range(u[0], u[1] + 1) for j in range(v[0], v[1] + 1)]
    quads = [proy(Hm, np.array([[i, j], [i + 1, j], [i + 1, j + 1], [i, j + 1]], float)) for i, j in tiles]
    cy = np.array([q[:, 1].mean() for q in quads]); y_hi, y_lo = cy.max(), cy.min()
    ola, dur = z.get("ola", 0.7), 0.22
    fill = np.zeros((H, W), np.float32); lines = np.zeros((H, W), np.float32)
    k_out = ease((z["t1"] - t) / z.get("sale", 0.35))
    for (i, j), q, c in zip(tiles, quads, cy):
        d = ola * (y_hi - c) / max(1.0, y_hi - y_lo)              # cerca (abajo) primero
        a = ease((t - z["t0"] - d) / dur) * k_out
        if a <= 0: continue
        cv2.fillPoly(fill, [np.int32(np.round(q * 4))], float(a), lineType=cv2.LINE_AA, shift=2)
        lw = max(2, int(round(np.sqrt(abs(cv2.contourArea(np.float32(q)))) * 0.022))) if z.get("rejilla", True) else z.get("grosor", 7)
        cv2.polylines(lines, [np.int32(np.round(q * 4))], True, float(a), lw, cv2.LINE_AA, shift=2)
    # solo piso
    fm = piso(bgr, T["ref"], region(Hm, u, v, 1 if z.get("rejilla", True) else 0.02))
    if z.get("superficie"):   # solo el color de la superficie (concreto): fuera carro, sombras muy oscuras y reflejos
        lab = cv2.cvtColor(cv2.GaussianBlur(bgr, (7, 7), 0), cv2.COLOR_BGR2LAB).astype(np.float32); ref = T["ref"]
        ok = (np.abs(lab[..., 1] - ref[1]) < 6) & (np.abs(lab[..., 2] - ref[2]) < 8) & (lab[..., 0] > ref[0] - 75)
        ok = cv2.morphologyEx(cv2.morphologyEx(ok.astype(np.uint8) * 255, cv2.MORPH_OPEN, K9), cv2.MORPH_CLOSE, K9)
        fm[ok == 0] = 0
    fm = fm.astype(np.float32) / 255
    for x0, y0, x1, y1 in z.get("excluir", []): fm[int(y0 * H):int(y1 * H), int(x0 * W):int(x1 * W)] = 0
    fm = cv2.GaussianBlur(fm, (0, 0), 2.0)
    glow = cv2.GaussianBlur(lines, (0, 0), 5.0)
    al = (fill * z.get("fuerza", 0.42) + np.clip(lines * 0.9 + glow * 1.4, 0, 1.2) * z.get("juntas", 0.9) * 0.5) * fm
    return al


enc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W // 2}x{H // 2}" if PREV else f"{W}x{H}",
                        "-r", pr["r_frame_rate"], "-i", "-"] + ([] if PREV else ["-i", src, "-map", "0:v", "-map", "1:a?"]) +
                       ["-c:v", "libx264", "-crf", "18" if PREV else "6", "-preset", "medium" if PREV else "slow", "-pix_fmt", "yuv420p",
                        "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709"] + ([] if PREV else ["-c:a", "copy"]) + [out],
                       stdin=subprocess.PIPE)
for i, fr in enumerate(frames()):
    o = fr
    if i in need:
        img = fr.astype(np.float32)
        for zi in need[i]:
            if i not in TR[zi]["H"]: continue
            a = capa(zi, i, fr)
            tint = hexrgb(Z[zi].get("color", "#FFD27A")) / 255.0
            luz = ((255 - img) * 0.6 + 40) * tint
            img = img + luz * a[..., None]
        o = np.clip(img + 0.5, 0, 255).astype(np.uint8)
        if DBG and i % 10 == 0: cv2.imwrite(os.path.join(DBG, f"f{i}.jpg"), cv2.resize(o, (540, 960)))
    if PREV:
        if i in need: enc.stdin.write(cv2.resize(o, (W // 2, H // 2), interpolation=cv2.INTER_AREA).tobytes())
    else:
        enc.stdin.write(o.tobytes())
enc.stdin.close(); enc.wait()
print(out)
