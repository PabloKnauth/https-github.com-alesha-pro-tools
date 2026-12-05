"""Cuadrícula de losetas del piso (para que el efecto de zona marque losetas completas).
Funciones:
  grid(gray, roi_mask) -> dict con la homografía piso->imagen (Hpi) en unidades de loseta: la loseta (i, j) es el cuadrado
  [i, i+1] x [j, j+1] del plano. Se obtiene de las juntas (líneas oscuras finas): dos familias de rectas -> dos puntos de fuga ->
  rectificación afín; el periodo y la fase de las juntas en cada familia dan el tamaño de la loseta.
Uso de prueba: python3 losetas.py cuadro.png poly.json(normalizado 0-1) salida.jpg
"""
import sys, json
import numpy as np, cv2


def juntas(gray, roi):
    bh = cv2.morphologyEx(gray, cv2.MORPH_BLACKHAT, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)))
    bh = cv2.GaussianBlur(bh, (3, 3), 0)
    bh[roi == 0] = 0
    return bh


def segmentos(bh):
    th = max(6, np.percentile(bh[bh > 0], 92)) if (bh > 0).any() else 10
    b = (bh > th).astype(np.uint8) * 255
    L = cv2.HoughLinesP(b, 1, np.pi / 360, 60, minLineLength=int(0.06 * b.shape[0]), maxLineGap=12)
    return np.zeros((0, 4)) if L is None else L.reshape(-1, 4).astype(np.float64)


def vp_ransac(segs, it=3000, tol_deg=1.2, rng=np.random.default_rng(1)):
    """Punto de fuga (homogéneo) más apoyado y los índices de sus segmentos."""
    P1 = np.c_[segs[:, :2], np.ones(len(segs))]; P2 = np.c_[segs[:, 2:], np.ones(len(segs))]
    Ls = np.cross(P1, P2); mid = (segs[:, :2] + segs[:, 2:]) / 2; d = segs[:, 2:] - segs[:, :2]
    ln = np.linalg.norm(d, axis=1); d /= ln[:, None]
    best, bi = None, np.array([], int)
    for _ in range(it):
        a, b = rng.choice(len(segs), 2, replace=False)
        v = np.cross(Ls[a], Ls[b])
        if abs(v[2]) > 1e-9:
            dirv = v[:2] / v[2] - mid
        else:
            dirv = np.tile(v[:2], (len(segs), 1))
        dirv /= np.linalg.norm(dirv, axis=1, keepdims=True) + 1e-12
        ang = np.degrees(np.arccos(np.clip(np.abs((dirv * d).sum(1)), 0, 1)))
        inl = np.where(ang < tol_deg)[0]
        sc = ln[inl].sum()
        if best is None or sc > best[0]: best, bi = (sc, v), inl
    # refinamiento: mínimos cuadrados (SVD) con los inliers
    A = Ls[bi] / np.linalg.norm(Ls[bi][:, :2], axis=1, keepdims=True)
    v = np.linalg.svd(A * ln[bi, None])[2][-1]
    return v, bi


def periodo(vals, w):
    """Periodo y fase de una serie de posiciones (ponderadas) de juntas paralelas."""
    lo, hi = np.percentile(vals, 1), np.percentile(vals, 99)
    n = 2048; hgram, ed = np.histogram(vals, n, (lo, hi), weights=w)
    step = ed[1] - ed[0]
    hgram = np.convolve(hgram, np.ones(5) / 5, "same")
    ac = np.correlate(hgram - hgram.mean(), hgram - hgram.mean(), "full")[n - 1:]
    # primer pico fuerte del autocorrelograma después del lóbulo central
    k0 = np.argmax(ac < 0) if (ac < 0).any() else 10
    k = k0 + np.argmax(ac[k0:n // 2])
    per = k * step
    ph = np.angle((hgram * np.exp(-2j * np.pi * (ed[:-1] + step / 2) / per)).sum()) / (2 * np.pi) * per
    return per, ph


def grid(gray, roi):
    bh = juntas(gray, roi)
    segs = segmentos(bh)
    if len(segs) < 8: return None
    v1, i1 = vp_ransac(segs)
    rest = np.setdiff1d(np.arange(len(segs)), i1)
    if len(rest) < 4: return None
    v2, i2 = vp_ransac(segs[rest]); i2 = rest[i2]
    # recta del infinito -> rectificación afín
    linf = np.cross(v1, v2); linf /= linf[2] if abs(linf[2]) > 1e-12 else 1
    Ha = np.array([[1, 0, 0], [0, 1, 0], linf], np.float64)
    def w2(H, p): q = np.c_[p, np.ones(len(p))] @ H.T; return q[:, :2] / q[:, 2:3]
    # direcciones de las dos familias en el plano afín (puntos de fuga van al infinito)
    d1 = (Ha @ v1)[:2]; d1 /= np.linalg.norm(d1); d2 = (Ha @ v2)[:2]; d2 /= np.linalg.norm(d2)
    n1 = np.array([-d1[1], d1[0]]); n2 = np.array([-d2[1], d2[0]])
    ys, xs = np.nonzero(bh > np.percentile(bh[bh > 0], 80))
    pts = w2(Ha, np.c_[xs, ys].astype(np.float64)); wt = bh[ys, xs].astype(np.float64)
    # periodo a lo largo de cada normal, solo con píxeles alineados con esa familia (orientación local)
    gx = cv2.Sobel(bh.astype(np.float32), cv2.CV_32F, 1, 0, 3)[ys, xs]; gy = cv2.Sobel(bh.astype(np.float32), cv2.CV_32F, 0, 1, 3)[ys, xs]
    res = []
    for v, n in ((v1, n1), (v2, n2)):
        # dirección hacia el punto de fuga en la imagen, por píxel
        dv = (v[:2] / v[2] - np.c_[xs, ys]) if abs(v[2]) > 1e-9 else np.tile(v[:2], (len(xs), 1))
        dv /= np.linalg.norm(dv, axis=1, keepdims=True) + 1e-12
        g = np.c_[gx, gy]; g /= np.linalg.norm(g, axis=1, keepdims=True) + 1e-9
        al = np.abs((g * dv).sum(1)) < 0.35       # gradiente perpendicular a la recta = píxel de esa familia
        res.append(periodo(pts[al] @ n, wt[al]))
    (p1, f1), (p2, f2) = res
    # plano de losetas: u = (n1·x - f1)/p1, v = (n2·x - f2)/p2  ->  matriz afín M (afín->losetas)
    M = np.array([[n1[0] / p1, n1[1] / p1, -f1 / p1], [n2[0] / p2, n2[1] / p2, -f2 / p2], [0, 0, 1]])
    Hip = M @ Ha                      # imagen -> losetas
    return {"Hip": Hip, "Hpi": np.linalg.inv(Hip), "segs": segs, "i1": i1, "i2": i2, "per": (p1, p2)}


def dibujar(img, G, rng_=12, col=(0, 255, 255)):
    H = G["Hpi"]
    for k in range(-rng_ * 4, rng_ * 4):
        for a in (0, 1):
            t = np.linspace(-rng_ * 4, rng_ * 4, 400)
            p = np.c_[np.full_like(t, k), t] if a == 0 else np.c_[t, np.full_like(t, k)]
            q = np.c_[p, np.ones(len(p))] @ H.T
            ok = q[:, 2] > 1e-6
            q = q[ok, :2] / q[ok, 2:3]
            q = q[(q[:, 0] > -50) & (q[:, 0] < img.shape[1] + 50) & (q[:, 1] > -50) & (q[:, 1] < img.shape[0] + 50)]
            if len(q) > 1: cv2.polylines(img, [np.int32(q)], False, col, 2, cv2.LINE_AA)
    return img


if __name__ == "__main__":
    im = cv2.imread(sys.argv[1]); g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
    Hh, Ww = g.shape
    roi = np.zeros_like(g)
    poly = np.array(json.load(open(sys.argv[2])), np.float32) * [Ww, Hh]
    cv2.fillPoly(roi, [np.int32(poly)], 255)
    G = grid(g, roi)
    o = im.copy()
    for i, s in enumerate(G["segs"]):
        c = (0, 0, 255) if i in G["i1"] else (255, 0, 0) if i in G["i2"] else (128, 128, 128)
        cv2.line(o, (int(s[0]), int(s[1])), (int(s[2]), int(s[3])), c, 3)
    dibujar(o, G)
    print("periodos afines", G["per"])
    cv2.imwrite(sys.argv[3], cv2.resize(o, (540, 960)))


# ---------- ajuste fino de una cuadrícula a las juntas (inicio aproximado a mano) ----------
def H_de_esquinas(P):
    """P: 4 puntos imagen de (0,0),(1,0),(0,1),(1,1) del plano de losetas -> H plano->imagen."""
    return cv2.getPerspectiveTransform(np.float32([[0, 0], [1, 0], [0, 1], [1, 1]]), np.float32(P))


def muestras_rejilla(H, ur, vr, n=60):
    pts = []
    for k in range(ur[0], ur[1] + 1):
        t = np.linspace(vr[0], vr[1], n * (vr[1] - vr[0])); pts.append(np.c_[np.full_like(t, k), t])
    for j in range(vr[0], vr[1] + 1):
        t = np.linspace(ur[0], ur[1], n * (ur[1] - ur[0])); pts.append(np.c_[t, np.full_like(t, j)])
    p = np.vstack(pts); q = np.c_[p, np.ones(len(p))] @ H.T
    return q[:, :2] / q[:, 2:3], q[:, 2]


def puntaje(H, bh, valid, ur, vr):
    q, z = muestras_rejilla(H, ur, vr)
    h, w = bh.shape
    ok = (z > 0) & (q[:, 0] >= 0) & (q[:, 0] < w - 1) & (q[:, 1] >= 0) & (q[:, 1] < h - 1)
    q = q[ok]
    if len(q) < 50: return 0.0
    xi, yi = q[:, 0].astype(int), q[:, 1].astype(int)
    m = valid[yi, xi] > 0
    if m.sum() < 50: return 0.0
    return float(bh[yi[m], xi[m]].mean())


def ajustar(P0, bh, valid, ur=(-3, 5), vr=(-2, 8), paso=4.0, sigmas=(2.0, 1.0)):
    """Ajuste local (pasos de pocos px, con penalización por alejarse del inicio) de las 4 esquinas."""
    from scipy.optimize import minimize
    P = np.float64(P0); x0 = P.ravel().copy()
    for sg in sigmas:
        bhs = cv2.GaussianBlur(bh.astype(np.float32), (0, 0), sg)
        f = lambda x: -puntaje(H_de_esquinas(x.reshape(4, 2)), bhs, valid, ur, vr) + 0.002 * ((x - x0) ** 2).mean()
        sim = np.vstack([P.ravel()] + [P.ravel() + paso * np.eye(8)[i] for i in range(8)])
        r = minimize(f, P.ravel(), method="Nelder-Mead", options={"initial_simplex": sim, "xatol": 0.2, "fatol": 1e-4, "maxiter": 3000})
        P = r.x.reshape(4, 2)
    return P, puntaje(H_de_esquinas(P), cv2.GaussianBlur(bh.astype(np.float32), (0, 0), 1.0), valid, ur, vr)


# ---------- modelo de cámara: buscar la cuadrícula por orientación (para tomas donde no se puede leer a mano) ----------
def K_de(f, W=1080, H=1920): return np.array([[f, 0, W / 2], [0, f, H / 2], [0, 0, 1.0]])


def calibrar(Hpi, W=1080, H=1920):
    """De una cuadrícula buena (plano de losetas -> imagen) saca focal f (px) y altura de la cámara (en losetas)."""
    best = None
    for f in np.linspace(500, 3000, 2501):
        B = np.linalg.inv(K_de(f, W, H)) @ Hpi; b1, b2 = B[:, 0], B[:, 1]
        e = abs(np.linalg.norm(b1) - np.linalg.norm(b2)) / np.linalg.norm(b1) + abs(b1 @ b2) / (np.linalg.norm(b1) * np.linalg.norm(b2))
        if best is None or e < best[0]: best = (e, f)
    f = best[1]; B = np.linalg.inv(K_de(f, W, H)) @ Hpi; lam = 1 / np.linalg.norm(B[:, 0])
    r1, r2, t = lam * B[:, 0], lam * B[:, 1], lam * B[:, 2]
    if t[2] < 0: r1, r2, t = -r1, -r2, -t
    R = np.c_[r1, r2, np.cross(r1, r2)]; C = -R.T @ t
    return f, abs(C[2]), best[0]


def H_camara(f, hc, yaw, pitch, roll, u0=0.0, v0=0.0, W=1080, H=1920):
    """Plano de losetas (u, v, 0) -> imagen, cámara a altura hc mirando con (yaw, pitch hacia abajo, roll) en grados."""
    y, p, r = np.radians([yaw, pitch, roll])
    R0 = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0.0]])
    Ryaw = np.array([[np.cos(y), np.sin(y), 0], [-np.sin(y), np.cos(y), 0], [0, 0, 1]])
    Rp = np.array([[1, 0, 0], [0, np.cos(p), -np.sin(p)], [0, np.sin(p), np.cos(p)]])
    Rr = np.array([[np.cos(r), -np.sin(r), 0], [np.sin(r), np.cos(r), 0], [0, 0, 1]])
    R = Rr @ Rp @ R0 @ Ryaw
    t = -R @ np.array([u0, v0, hc])
    return K_de(f, W, H) @ np.c_[R[:, 0], R[:, 1], t]


def buscar_orientacion(bh, valid, f, hc, yaws=np.arange(0, 90, 1.0), pitches=np.arange(5, 80, 1.0), rolls=np.arange(-10, 10.1, 1.0),
                       escalas=(1.0,), W=1080, H=1920):
    """Orientación cuya rejilla (fase libre) explica mejor las juntas. Devuelve la mejor H con la fase ya ajustada."""
    sel = (bh > np.percentile(bh[valid > 0], 85)) & (valid > 0)
    ys, xs = np.nonzero(sel); w = bh[ys, xs].astype(np.float64)
    if len(xs) > 40000:
        k = np.random.default_rng(0).choice(len(xs), 40000, replace=False); xs, ys, w = xs[k], ys[k], w[k]
    P = np.c_[xs, ys, np.ones(len(xs))].T
    best = (-1, None)
    for s in escalas:
        for pt in pitches:
            for rl in rolls:
                for yw in yaws:
                    Hm = H_camara(f, hc * s, yw, pt, rl, W=W, H=H)
                    q = np.linalg.solve(Hm, P); z = q[2]
                    ok = z > 1e-9
                    if ok.sum() < 1000: continue
                    u, v = q[0, ok] / z[ok], q[1, ok] / z[ok]; ww = w[ok]
                    Su = (ww * np.exp(2j * np.pi * u)).sum(); Sv = (ww * np.exp(2j * np.pi * v)).sum()
                    sc = (abs(Su) + abs(Sv)) / ww.sum()
                    if sc > best[0]: best = (sc, (s, pt, rl, yw, Su, Sv))
    sc, (s, pt, rl, yw, Su, Sv) = best
    # fase: líneas en u = k  ->  desplazar u0 para que la fase sea 0
    u0 = np.angle(Su) / (2 * np.pi); v0 = np.angle(Sv) / (2 * np.pi)
    Hm = H_camara(f, hc * s, yw, pt, rl, W=W, H=H)
    T = np.array([[1, 0, u0], [0, 1, v0], [0, 0, 1.0]])   # (u', v') nuevas con juntas en enteros: u = u' + u0
    return Hm @ T, sc, (s, pt, rl, yw)


def H_de_fugas(vA, vB, f, hc, u0=0.0, v0=0.0, W=1080, H=1920):
    """Plano de losetas -> imagen a partir de los dos puntos de fuga (direcciones de las juntas), focal y altura de cámara."""
    Ki = np.linalg.inv(K_de(f, W, H))
    dA = Ki @ np.array([vA[0], vA[1], 1.0]); dA /= np.linalg.norm(dA)
    dB = Ki @ np.array([vB[0], vB[1], 1.0]); dB -= (dB @ dA) * dA; dB /= np.linalg.norm(dB)
    n = np.cross(dA, dB)
    if n[1] < 0: n = -n                      # normal del piso hacia abajo en coordenadas de cámara (y de imagen crece hacia abajo)
    t = hc * n + u0 * dA + v0 * dB
    return K_de(f, W, H) @ np.c_[dA, dB, t]


def fase(vA, vB, f, hc, bh, valid, ur, vr, n=40):
    b = cv2.GaussianBlur(bh.astype(np.float32), (0, 0), 1.5); best = (-1, None)
    for u0 in np.linspace(0, 1, n, endpoint=False):
        for v0 in np.linspace(0, 1, n, endpoint=False):
            Hm = H_de_fugas(vA, vB, f, hc, u0, v0)
            s = puntaje(Hm, b, valid, ur, vr)
            if s > best[0]: best = (s, Hm)
    return best
