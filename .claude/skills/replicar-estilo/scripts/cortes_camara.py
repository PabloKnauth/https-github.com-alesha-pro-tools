"""Cortes, destellos, desenfoque y movimiento de cámara (zoom, paneo, temblor) de un video, cuadro por cuadro.
Uso: python3 cortes_camara.py video.mp4 salida.json
"""
import sys
import numpy as np
import cv2
from comun import probe, frames, save_json

W_AN = 270  # ancho de análisis (suficiente para cortes y flujo óptico, rápido)


def analizar(path, meta=None):
    meta = meta or probe(path)
    fps = meta["fps"]
    G = np.stack(list(frames(path, W_AN, gray=True, meta=meta)))
    n = len(G)
    L = G.reshape(n, -1).mean(1)
    d = np.zeros(n); hd = np.zeros(n)
    hists = [cv2.calcHist([g], [0], None, [32], [0, 256]).ravel() / g.size for g in G]
    for i in range(1, n):
        d[i] = np.abs(G[i].astype(np.int16) - G[i - 1]).mean()
        hd[i] = 0.5 * np.abs(hists[i] - hists[i - 1]).sum()
    med = np.median(d[1:]); mad = np.median(np.abs(d[1:] - med)) + 1e-6

    # destellos: subida brusca de luma que regresa en <= 8 cuadros (no es corte: el contenido de antes vuelve)
    flashes = []
    i = 1
    while i < n - 1:
        if L[i] - L[i - 1] > 22:
            j = i
            while j < min(n - 1, i + 8) and L[j] - L[i - 1] > 10: j += 1
            if j < min(n - 1, i + 8):
                peak = int(np.argmax(L[i:j + 1]) + i)
                flashes.append({"t": round(i / fps, 3), "frames": j - i, "luma_pico": round(float(L[peak]), 1),
                                "tipo": "blanco" if L[peak] > 200 else "brillo"})
                i = j + 1; continue
        i += 1
    flash_idx = set()
    for f in flashes:
        s = int(round(f["t"] * fps)); flash_idx.update(range(s, s + f["frames"] + 2))

    # transformación de similitud entre cuadros consecutivos (flujo LK + RANSAC) y residuo tras alinear:
    # un corte de salto (misma toma, pose distinta) deja un residuo alto aunque la imagen "se parezca"
    T = [(1.0, 0.0, 0.0, 0.0, 0.0)] * n; res = np.zeros(n)
    cx, cy = G.shape[2] / 2, G.shape[1] / 2
    for i in range(1, n):
        p0 = cv2.goodFeaturesToTrack(G[i - 1], 300, 0.01, 6)
        s_, tx, ty, rot, q = 1.0, 0.0, 0.0, 0.0, 0.0; M = None
        if p0 is not None and len(p0) >= 12:
            p1, st, _ = cv2.calcOpticalFlowPyrLK(G[i - 1], G[i], p0, None, winSize=(21, 21), maxLevel=3)
            ok = st.ravel() == 1
            if ok.sum() >= 10:
                M, msk = cv2.estimateAffinePartial2D(p0[ok], p1[ok], method=cv2.RANSAC, ransacReprojThreshold=1.5)
                if M is not None:
                    s_ = float(np.hypot(M[0, 0], M[1, 0])); rot = float(np.degrees(np.arctan2(M[1, 0], M[0, 0])))
                    tx = float(M[0, 0] * cx + M[0, 1] * cy + M[0, 2] - cx); ty = float(M[1, 0] * cx + M[1, 1] * cy + M[1, 2] - cy)
                    q = float(msk.mean())
        T[i] = (s_, tx, ty, rot, q)
        warped = cv2.warpAffine(G[i - 1], M, (G.shape[2], G.shape[1]), borderMode=cv2.BORDER_REPLICATE) if M is not None else G[i - 1]
        res[i] = np.abs(warped.astype(np.int16) - G[i]).mean()
    rmed = np.median(res[1:]); rmad = np.median(np.abs(res[1:] - rmed)) + 1e-6

    # cortes duros: salto fuerte respecto a la vecindad, y en histograma o en píxeles; cortes de salto: residuo alineado
    cuts = []
    for i in range(1, n):
        if i in flash_idx: continue
        neigh = max(d[max(1, i - 3):i].max() if i > 1 else 0, d[i + 1:i + 4].max() if i + 1 < n else 0)
        strong = d[i] > max(med + 10 * mad, 9) and d[i] > 2.2 * max(neigh, 1)
        rn = max(res[max(1, i - 3):i].max() if i > 1 else 0, res[i + 1:i + 4].max() if i + 1 < n else 0)
        jump = res[i] > max(rmed + 8 * rmad, 3.0) and res[i] > 2.0 * max(rn, 0.5)
        if strong or (hd[i] > 0.35 and d[i] > 2 * max(neigh, 1)) or jump:
            # zoom rápido de cámara (mismo contenido, transformación limpia): residuo bajo frente al cambio -> no es corte
            if T[i][4] > 0.5 and res[i] < 0.45 * d[i] and abs(T[i][0] - 1) > 0.01: continue
            cuts.append(i)
    # fundidos: cambio gradual sostenido (opcional, informativo)
    lap = np.array([cv2.Laplacian(g, cv2.CV_64F).var() for g in G])

    # movimiento de cámara por toma: transformación de similitud entre cuadros consecutivos (flujo LK + RANSAC)
    bounds = [0] + cuts + [n]
    shots = []
    for a, b in zip(bounds, bounds[1:]):
        S = [1.0]; X = [0.0]; Y = [0.0]; R = [0.0]; inl = []
        for i in range(a + 1, b):
            s_, tx, ty, rot, q = T[i]
            if q: inl.append(q)
            S.append(S[-1] * s_); X.append(X[-1] + tx); Y.append(Y[-1] + ty); R.append(R[-1] + rot)
        S = np.array(S); X = np.array(X) * meta["width"] / W_AN; Y = np.array(Y) * meta["width"] / W_AN
        dur = (b - a) / fps
        # temblor: componente de alta frecuencia de la traslación (px de la referencia)
        def hf(v):
            if len(v) < 7: return 0.0
            k = np.ones(7) / 7; sm = np.convolve(np.pad(v, 3, mode="edge"), k, "valid")
            return float(np.sqrt(((v - sm) ** 2).mean()))
        # golpes de zoom dentro de la toma (zoom digital rápido): cambio > 4 % en <= 3 cuadros
        punches = []
        for i in range(6, len(S) - 2):  # lejos del borde de la toma: ahí el "zoom" es el propio corte
            r = S[i] / S[i - 3]
            if abs(r - 1) > 0.04 and (not punches or (a + i) / fps - punches[-1]["t"] > 0.25):
                punches.append({"t": round((a + i - 3) / fps, 3), "ratio": round(float(r), 3), "frames": 3})
        # movimientos suaves de zoom (acercamiento/alejamiento con easing): tramos con |dS/dt| > 3 %/s sostenido >= 4 cuadros
        moves = []
        if len(S) > 5:
            vel = np.gradient(np.convolve(np.pad(S, 2, mode="edge"), np.ones(5) / 5, "valid")) * fps
            on = np.abs(vel) > 0.03; i = 0
            while i < len(on):
                if on[i]:
                    j = i
                    while j + 1 < len(on) and on[j + 1] and np.sign(vel[j + 1]) == np.sign(vel[i]): j += 1
                    if j - i + 1 >= 4 and abs(S[min(j + 1, len(S) - 1)] / S[i] - 1) >= 0.02:
                        moves.append({"t": round((a + i) / fps, 3), "dur": round((j - i + 1) / fps, 3),
                                      "ratio": round(float(S[min(j + 1, len(S) - 1)] / S[i]), 3),
                                      "tipo": "acercamiento" if vel[i] > 0 else "alejamiento"})
                    i = j + 1
                else: i += 1
        shots.append({"t0": round(a / fps, 3), "t1": round(b / fps, 3), "dur": round(dur, 3),
                      "zoom_total": round(float(S[-1]), 4), "zoom_max": round(float(S.max()), 4), "zoom_min": round(float(S.min()), 4),
                      "zoom_vel_pct_s": round(float((S[-1] - 1) * 100 / max(dur, 1e-3)), 2),
                      "paneo_px": [round(float(X[-1]), 1), round(float(Y[-1]), 1)], "rot_deg": round(float(R[-1]), 2),
                      "temblor_px": round(hf(X) + hf(Y), 2), "golpes_zoom": punches, "movimientos_zoom": moves,
                      "nitidez_rel": round(float(np.median(lap[a:b]) / (np.median(lap) + 1e-6)), 2),
                      "confianza": round(float(np.mean(inl)) if inl else 0.0, 2),
                      "curva_zoom": [round(float(v), 4) for v in S[:: max(1, len(S) // 24)]]})
    # mismo plano antes/después del corte (corte de salto) y relación de zoom entre ambos lados: ORB + RANSAC sobre
    # el fondo estático (la persona cambia de pose en un corte de salto, el fondo no)
    orb = cv2.ORB_create(1500); bf = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)
    def zoom_corte(i):
        a = cv2.resize(G[i - 1], None, fx=2, fy=2); b = cv2.resize(G[i], None, fx=2, fy=2)
        ka, da = orb.detectAndCompute(a, None); kb, db = orb.detectAndCompute(b, None)
        if da is None or db is None or len(ka) < 20 or len(kb) < 20: return None, 0
        m = bf.match(da, db)
        if len(m) < 20: return None, 0
        pa = np.float32([ka[x.queryIdx].pt for x in m]); pb = np.float32([kb[x.trainIdx].pt for x in m])
        M, msk = cv2.estimateAffinePartial2D(pa, pb, method=cv2.RANSAC, ransacReprojThreshold=3)
        if M is None: return None, 0
        inl = int(msk.sum())
        return float(np.hypot(M[0, 0], M[1, 0])), inl
    for k, c in enumerate(cuts):
        s_, tx, ty, rot, q = T[c]
        zs, inl = zoom_corte(c)
        same = zs is not None and inl >= 25 and abs(zs - 1) < 0.6
        rel = round(zs, 3) if same else None
        # desenfoque de transición: nitidez en +-2 cuadros vs mediana de la toma
        w = lap[max(0, c - 2):c + 3]
        shots_k = shots[k + 1] if k + 1 < len(shots) else shots[-1]
        cuts[k] = {"t": round(c / fps, 3), "frame": int(c), "salto_mismo_plano": rel is not None, "zoom_relativo": rel,
                   "blur_transicion": bool(w.min() < 0.45 * np.median(lap)), "dif": round(float(d[c]), 1),
                   "residuo": round(float(res[c]), 1), "tipo": "salto" if same else "duro"}
    durs = [s["dur"] for s in shots]
    return {"cortes": cuts, "tomas": shots, "destellos": flashes,
            "resumen": {"n_cortes": len(cuts), "toma_mediana_s": round(float(np.median(durs)), 2),
                        "toma_media_s": round(float(np.mean(durs)), 2), "cortes_por_10s": round(len(cuts) * 10 / meta["duration"], 2),
                        "luma_media": round(float(L.mean()), 1)}}


if __name__ == "__main__":
    r = analizar(sys.argv[1])
    save_json(r, sys.argv[2])
    print(r["resumen"], f"{len(r['destellos'])} destellos")
