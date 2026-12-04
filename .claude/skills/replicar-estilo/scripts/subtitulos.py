"""Subtítulos y textos en pantalla: OCR en el tiempo, posición, tamaño, colores (relleno, contorno, sombra, caja),
color de acento / palabra activa, palabras por bloque, mayúsculas, animación de entrada/salida, sincronía con la voz
y si el texto va DETRÁS de la persona.
Uso: python3 subtitulos.py video.mp4 salida.json [--palabras words.json] [--fps-ocr 5] [--recortes dir]
"""
import argparse, difflib, os, re
import numpy as np
import cv2
from comun import probe, frames, frame_at, kmeans, hexc, save_json, seg_model, person_mask


def norm(t):
    return re.sub(r"[^\wáéíóúñü ]", "", t.lower()).strip()


def rect(box):
    b = np.array(box, np.float32)
    return [float(b[:, 0].min()), float(b[:, 1].min()), float(b[:, 0].max()), float(b[:, 1].max())]


def iou(a, b):
    ix = max(0, min(a[2], b[2]) - max(a[0], b[0])); iy = max(0, min(a[3], b[3]) - max(a[1], b[1]))
    i = ix * iy; u = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - i
    return i / u if u > 0 else 0


def unir_fila(dets):
    """Une fragmentos de una misma línea (p. ej. texto cortado por la cabeza de la persona): misma altura, misma fila,
    separación horizontal < 3 alturas."""
    dets = sorted(dets, key=lambda d: d[0][0]); out = []
    for r, t, s in dets:
        for k, (r2, t2, s2) in enumerate(out):
            h1, h2 = r[3] - r[1], r2[3] - r2[1]
            vy = min(r[3], r2[3]) - max(r[1], r2[1])
            gap = r[0] - r2[2]
            if 0.8 < h1 / max(h2, 1) < 1.25 and vy > 0.6 * min(h1, h2) and -0.2 * h1 < gap < 3 * max(h1, h2):
                out[k] = ([min(r[0], r2[0]), min(r[1], r2[1]), max(r[2], r2[2]), max(r[3], r2[3])], t2 + " " + t, min(s, s2)); break
        else:
            out.append((r, t, s))
    return out


def ocr_tracks(path, meta, fps_ocr, width):
    from rapidocr_onnxruntime import RapidOCR
    ocr = RapidOCR()
    sc = meta["width"] / width
    tracks, k = [], 0
    for k, fr in enumerate(frames(path, width, fps=fps_ocr, meta=meta)):
        t = k / fps_ocr
        res, _ = ocr(fr)
        dets = [(rect(b), txt, float(s)) for b, txt, s in (res or []) if float(s) > 0.6 and len(norm(txt)) >= 1]
        dets = unir_fila(dets)
        for r, txt, s in dets:
            r = [v * sc for v in r]
            best, bi = None, 0
            for tr in tracks:
                if tr["last"] != k - 1: continue
                ov = iou(r, tr["rect"])
                sim = difflib.SequenceMatcher(None, norm(txt), norm(tr["text"])).ratio()
                cont = norm(txt) in norm(tr["text"]) or norm(tr["text"]) in norm(txt)
                if (ov > 0.6 and sim >= 0.35 or ov > 0.25 and (sim >= 0.6 or cont)) and ov + sim > bi: best, bi = tr, ov + sim
            if best:
                if norm(txt) != norm(best["text"]): best["cambios"].append([round(t, 3), txt])
                best.update(rect=r, text=txt if len(norm(txt)) >= len(norm(best["text"])) else best["text"], last=k)
                best["rects"].append(r); best["scores"].append(s)
            else:
                tracks.append({"rect": r, "text": txt, "first": k, "last": k, "rects": [r], "scores": [s], "cambios": [], "texto_inicial": txt})
    out = []
    for tr in tracks:
        R = np.median(np.array(tr["rects"]), 0)
        out.append({"t0": round(tr["first"] / fps_ocr, 3), "t1": round((tr["last"] + 1) / fps_ocr, 3), "texto": tr["text"],
                    "texto_inicial": tr["texto_inicial"], "rect": [round(float(v), 1) for v in R], "cambios": tr["cambios"],
                    "score": round(float(np.mean(tr["scores"])), 3), "muestras": len(tr["rects"])})
    return out


def group_pages(tr):
    """Une líneas simultáneas y apiladas en un mismo bloque (página): solo de la misma clase y altura de línea parecida."""
    tr = sorted(tr, key=lambda x: (x["t0"], x["rect"][1]))
    pages = []
    for x in tr:
        for p in pages:
            if p["lineas"][0].get("habla") != x.get("habla"): continue
            h0 = p["lineas"][0]["rect"][3] - p["lineas"][0]["rect"][1]; h1 = x["rect"][3] - x["rect"][1]
            if not 0.6 < h1 / max(h0, 1) < 1.65: continue
            ov = min(p["t1"], x["t1"]) - max(p["t0"], x["t0"])
            h = x["rect"][3] - x["rect"][1]
            near = abs(x["rect"][1] - p["rect"][3]) < 1.2 * h or abs(p["rect"][1] - x["rect"][3]) < 1.2 * h
            if ov > 0.7 * min(p["t1"] - p["t0"], x["t1"] - x["t0"]) and near:
                p["lineas"].append(x)
                p["rect"] = [min(p["rect"][0], x["rect"][0]), min(p["rect"][1], x["rect"][1]), max(p["rect"][2], x["rect"][2]), max(p["rect"][3], x["rect"][3])]
                p["t0"] = min(p["t0"], x["t0"]); p["t1"] = max(p["t1"], x["t1"]); break
        else:
            pages.append({"t0": x["t0"], "t1": x["t1"], "rect": list(x["rect"]), "lineas": [x]})
    for p in pages:
        p["lineas"].sort(key=lambda l: l["rect"][1])
        p["texto"] = " / ".join(l["texto"] for l in p["lineas"])
    return pages


def colores(fr, R, meta):
    """Relleno, acento, contorno, sombra y caja de un texto en el cuadro `fr` (RGB, resolución completa)."""
    H, W = fr.shape[:2]
    x0, y0, x1, y1 = [int(round(v)) for v in R]
    h = max(4, y1 - y0); pad = int(0.6 * h)
    X0, Y0, X1, Y1 = max(0, x0 - pad), max(0, y0 - pad), min(W, x1 + pad), min(H, y1 + pad)
    crop = fr[Y0:Y1, X0:X1].astype(np.float32)
    inb = np.zeros(crop.shape[:2], bool); inb[y0 - Y0:y1 - Y0, x0 - X0:x1 - X0] = True
    if inb.sum() < 30 or (~inb).sum() < 30: return {}, None
    C, P = kmeans(crop[inb], 5)
    ring = crop[~inb]
    def frac(c, px): return float((np.linalg.norm(px - c, axis=1) < 38).mean())
    cand = []
    for c, p in zip(C, P):
        pr = frac(c, ring)
        if p >= 0.06: cand.append((p / (pr + 0.02), c, p, pr))
    cand.sort(key=lambda z: -z[0])
    if not cand: return {}, None
    fill = cand[0][1]
    out = {"relleno": hexc(fill), "relleno_prop": round(float(cand[0][2]), 3)}
    fm = (np.linalg.norm(crop - fill, axis=2) < 40) & inb
    # acento: otro color "de texto" (poco presente fuera de la caja), saturado y distinto del relleno
    for score, c, p, pr in cand[1:]:
        sat = (c.max() - c.min()) / (c.max() + 1e-6)
        if score > 2.5 and sat > 0.35 and np.linalg.norm(c - fill) > 70 and p >= 0.04:
            out["acento"] = hexc(c); out["acento_prop"] = round(float(p), 3); break
    if "acento" in out:
        am = (np.linalg.norm(crop - np.array([int(out["acento"][i:i + 2], 16) for i in (1, 3, 5)]), axis=2) < 40) & inb
        fm_all = fm | am
    else:
        am, fm_all = None, fm
    # contorno: banda alrededor del texto con color uniforme y distinto
    u8 = fm_all.astype(np.uint8)
    band_best = None
    for k in (2, 3, 5, 7):
        band = cv2.dilate(u8, np.ones((2 * k + 1, 2 * k + 1), np.uint8)).astype(bool) & ~fm_all
        if band.sum() < 20: continue
        bc = np.median(crop[band], 0); sd = float(np.linalg.norm(crop[band].std(0)))
        if sd < 45 and np.linalg.norm(bc - fill) > 90:
            band_best = (k, bc, sd)
        else:
            break
    if band_best:
        k, bc, sd = band_best
        ringc, _ = kmeans(ring, 3)
        if min(np.linalg.norm(ringc - bc, axis=1)) > 25 or sd < 25:
            out["contorno"] = hexc(bc); out["contorno_px"] = int(k)
    # sombra: oscurecimiento desplazado abajo-derecha respecto al fondo cercano
    lum = crop.mean(2); base = float(np.median(lum[~inb]))
    best = (0, 0, 0)
    for dx, dy in [(0, 3), (2, 3), (3, 5), (4, 6), (0, 6), (6, 8), (0, 10)]:
        sh = np.roll(np.roll(fm_all, dy, 0), dx, 1) & ~cv2.dilate(u8, np.ones((3, 3), np.uint8)).astype(bool)
        if sh.sum() < 20: continue
        dark = base - float(lum[sh].mean())
        if dark > best[0]: best = (dark, dx, dy)
    if best[0] > 30 and "contorno" not in out:
        out["sombra"] = {"dx": best[1], "dy": best[2], "oscurece": round(best[0], 1)}
    # caja / barra / vidrio detrás del texto: el margen junto al texto contra un anillo lejano.
    # Caja sólida: color uniforme; vidrio translúcido: más oscuro y sin textura (desenfoque) que el fondo lejano.
    g = cv2.cvtColor(crop.astype(np.uint8), cv2.COLOR_RGB2GRAY).astype(np.float32)
    tex = np.abs(cv2.Laplacian(g, cv2.CV_32F, ksize=3))
    def ringm(r0, r1):
        k0 = max(1, int(r0 * h)); k1 = max(k0 + 1, int(r1 * h))
        d1 = cv2.dilate(inb.astype(np.uint8), np.ones((2 * k1 + 1,) * 2, np.uint8)).astype(bool)
        d0 = cv2.dilate(inb.astype(np.uint8), np.ones((2 * k0 + 1,) * 2, np.uint8)).astype(bool)
        return d1 & ~d0 & ~fm_all
    # anillo interior: el relleno interno del rectángulo del OCR fuera de las letras + 0.15h alrededor
    rin = (inb & ~cv2.dilate(fm_all.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)) | ringm(0.02, 0.15)
    # anillo exterior: lejos (fuera del recorte el resto es fondo); usar el borde del recorte
    rout = np.zeros_like(inb); m = max(2, int(0.12 * h)); rout[:m] = rout[-m:] = True; rout[:, :m] = rout[:, -m:] = True
    if rin.sum() > 40 and rout.sum() > 40:
        lin, lout = float(g[rin].mean()), float(g[rout].mean())
        tin, tout = float(np.median(tex[rin])), float(np.median(tex[rout]))
        cin = np.median(crop[rin], 0); sdin = float(np.linalg.norm(crop[rin].std(0)))
        caja = None
        if sdin < 22 and np.linalg.norm(cin - np.median(crop[rout], 0)) > 35:
            caja = {"tipo": "sólida", "color": hexc(cin)}
        elif lin < 0.8 * lout or (tin < 0.55 * tout and tout > 3):
            alpha = max(0.0, min(1.0, 1 - lin / max(lout, 1)))
            caja = {"tipo": "vidrio" if tin < 0.55 * tout else "translúcida", "color": hexc(cin), "oscurece": round(1 - lin / max(lout, 1), 2),
                    "alfa_aprox": round(alpha, 2), "textura_rel": round(tin / max(tout, 1e-3), 2)}
        if caja:
            cy = (y0 + y1) // 2 - Y0
            out["caja"] = caja
    ys, xs = np.where(fm_all)
    if len(ys):
        out["tinta_px"] = {"alto": int(ys.max() - ys.min() + 1), "ancho": int(xs.max() - xs.min() + 1),
                           "y_centro": int((ys.max() + ys.min()) / 2 + Y0), "x_centro": int((xs.max() + xs.min()) / 2 + X0)}
    return out, {"fill": fill, "crop_box": (X0, Y0, X1, Y1), "accent_mask": am, "fill_mask": fm_all}


def _tinta(fr, box, h, claro=True):
    """Máscara de letras por top-hat (claras) o black-hat (oscuras): no depende del color exacto ni de la opacidad."""
    X0, Y0, X1, Y1 = box
    g = cv2.cvtColor(np.ascontiguousarray(fr[Y0:Y1, X0:X1]), cv2.COLOR_RGB2GRAY)
    k = max(9, int(0.45 * h) | 1)
    el = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))
    th = cv2.morphologyEx(g, cv2.MORPH_TOPHAT if claro else cv2.MORPH_BLACKHAT, el)
    return th > 38


def animacion(path, meta, R, fill_rgb, t, entrada=True):
    """Curva de las letras alrededor de t a cuadro completo: tamaño (escala), centro (desliza), cantidad (opacidad)."""
    H, W = meta["height"], meta["width"]
    x0, y0, x1, y1 = R; h = y1 - y0
    box = (int(max(0, x0 - 0.8 * h)), int(max(0, y0 - 1.0 * h)), int(min(W, x1 + 0.8 * h)), int(min(H, y1 + 1.0 * h)))
    claro = float(np.mean(fill_rgb)) > 110
    st = max(0, t - 0.35) if entrada else max(0, t - 0.45)
    curve = []
    for f in frames(path, W, meta=meta, start=st, dur=0.8):
        m = _tinta(f, box, h, claro)
        rows = np.where(m.sum(1) >= 3)[0]; cols = np.where(m.sum(0) >= 2)[0]
        curve.append((int(m.sum()), int(rows.max() - rows.min() + 1) if len(rows) > 2 else 0,
                      float(rows.mean() + box[1]) if len(rows) > 2 else None, int(cols.max() - cols.min() + 1) if len(cols) > 2 else 0))
    if len(curve) < 6: return {"tipo": "desconocida"}
    fps = meta["fps"]
    if not entrada:
        ref = np.median([c[0] for c in curve[:4]])
        if ref < 30: return {"tipo": "desconocida"}
        off = next((i for i, c in enumerate(curve) if c[0] < 0.15 * ref), None)
        if off is None: return {"tipo": "reemplazo (sigue otro texto)"}
        fade = sum(1 for c in curve[max(0, off - 6):off] if 0.15 * ref < c[0] < 0.75 * ref)
        return {"tipo": "desvanece" if fade >= 2 else "corte", "cuadros": int(fade), "t_sale": round(st + off / fps, 3)}
    ref_i = len(curve) - 4
    ref = (np.median([c[0] for c in curve[ref_i:]]), np.median([c[1] for c in curve[ref_i:]]),
           np.median([c[2] for c in curve[ref_i:] if c[2] is not None] or [0]), np.median([c[3] for c in curve[ref_i:]]))
    if ref[0] < 30: return {"tipo": "desconocida"}
    # inicio: primer cuadro desde el que la tinta se mantiene >= 15 % (antes: vacío o el texto anterior)
    low = [i for i, c in enumerate(curve[:ref_i]) if c[0] < 0.15 * ref[0]]
    if not low:
        # había otro texto en el mismo sitio: buscar el cambio (salto de forma) más grande
        dif = [abs(curve[i][3] - curve[i - 1][3]) + abs(curve[i][1] - curve[i - 1][1]) for i in range(1, ref_i + 1)]
        a = int(np.argmax(dif)) + 1 if dif else 0
        reemplazo = True
    else:
        a = low[-1] + 1; reemplazo = False
    seq = curve[a:a + 14]
    hs = [c[1] / max(ref[1], 1) for c in seq]; ws = [c[3] / max(ref[3], 1) for c in seq]; cnt = [c[0] / ref[0] for c in seq]
    dy = [(c[2] - ref[2]) if c[2] is not None else 0 for c in seq]
    ok = lambda j: abs(hs[j] - 1) < 0.05 and abs(ws[j] - 1) < 0.06 and abs(cnt[j] - 1) < 0.15 and abs(dy[j]) < 0.06 * h
    settle = next((i for i in range(len(seq)) if all(ok(j) for j in range(i, len(seq)))), len(seq))
    tipo = "corte (reemplazo)" if reemplazo else "corte"
    if settle >= 2:
        sl = abs(dy[0]) > 0.15 * h
        if max(hs) > 1.05 and min(hs[:3]) < 0.97: tipo = "pop (escala con rebote)"
        elif hs[0] < 0.9 or ws[0] < 0.9 and abs(ws[0] - hs[0]) < 0.15: tipo = "crece (escala)"
        elif ws[0] < 0.75 and hs[0] > 0.85: tipo = "escritura (de izquierda a derecha)"
        elif cnt[0] < 0.6: tipo = "aparece (fundido)"
        else: tipo = "anima"
        if sl: tipo += " + desliza " + ("desde abajo" if dy[0] > 0 else "desde arriba")
    return {"tipo": tipo, "cuadros": int(settle), "escala_inicial": round(hs[0], 2), "escala_max": round(max(hs), 2),
            "dy_inicial_px": round(dy[0], 1), "opacidad_inicial": round(cnt[0], 2), "t_aparece": round(st + a / fps, 3),
            "curva": [[round(x, 2) for x in (hs[j], ws[j], cnt[j], dy[j] / max(h, 1))] for j in range(len(seq))]}


def analizar(path, meta=None, palabras=None, fps_ocr=5, recortes=None, detras=True):
    meta = meta or probe(path)
    width = min(meta["width"], 720)
    tr = ocr_tracks(path, meta, fps_ocr, width)
    spoken = [(w[0], w[1], norm(w[2])) for w in (palabras or [])]
    for x in tr:  # ¿la línea dice lo que se oye en ese momento?
        toks = norm(x["texto"]).split()
        near = [w for w in spoken if x["t0"] - 1.5 <= w[0] <= x["t1"] + 1.0]
        x["habla"] = bool(toks) and sum(1 for t in toks if any(difflib.SequenceMatcher(None, t, w[2]).ratio() > 0.75 for w in near)) / len(toks) >= 0.5
    pages = group_pages(tr)
    seg = seg_model() if detras else None
    if recortes: os.makedirs(recortes, exist_ok=True)
    out = []
    for k, p in enumerate(pages):
        toks = norm(p["texto"].replace("/", " ")).split()
        # ¿es subtítulo (dice lo que se oye) o gráfico fijo?
        near = [w for w in spoken if p["t0"] - 1.5 <= w[0] <= p["t1"] + 1.0]
        hits = sum(1 for t in toks if any(difflib.SequenceMatcher(None, t, w[2]).ratio() > 0.75 for w in near))
        es_sub = bool(toks) and (hits / len(toks) >= 0.5 if spoken else (p["t1"] - p["t0"] < 3.5))
        tm = (p["t0"] + p["t1"]) / 2
        fr = frame_at(path, tm, meta=meta)
        if fr is None: continue
        col, aux = colores(fr, p["rect"], meta)
        R = p["rect"]
        item = {"id": k, "t0": p["t0"], "t1": p["t1"], "texto": p["texto"], "es_subtitulo": es_sub, "lineas": len(p["lineas"]),
                "palabras": len(toks), "mayusculas": round(sum(c.isupper() for c in p["texto"]) / max(1, sum(c.isalpha() for c in p["texto"])), 2),
                "caja_norm": [round(R[0] / meta["width"], 4), round(R[1] / meta["height"], 4), round(R[2] / meta["width"], 4), round(R[3] / meta["height"], 4)],
                "y_centro_norm": round((R[1] + R[3]) / 2 / meta["height"], 4), "x_centro_norm": round((R[0] + R[2]) / 2 / meta["width"], 4),
                "alto_linea_px": round((p["lineas"][0]["rect"][3] - p["lineas"][0]["rect"][1]), 1),
                "ancho_norm": round((R[2] - R[0]) / meta["width"], 4), "colores": col,
                "revelado": "palabra por palabra" if any(l["cambios"] for l in p["lineas"]) else "bloque completo",
                "cambios": [c for l in p["lineas"] for c in l["cambios"]]}
        if aux is not None:
            item["entrada"] = animacion(path, meta, R, aux["fill"], p["t0"], True)
            item["salida"] = animacion(path, meta, R, aux["fill"], p["t1"], False)
            # palabra activa: ¿el acento se mueve por las palabras durante el bloque?
            if "acento" in col and p["t1"] - p["t0"] > 0.4:
                acc = np.array([int(col["acento"][i:i + 2], 16) for i in (1, 3, 5)], np.float32)
                xs = []
                for tt in np.linspace(p["t0"] + 0.05, p["t1"] - 0.05, 6):
                    f2 = frame_at(path, tt, meta=meta)
                    if f2 is None: continue
                    X0, Y0, X1, Y1 = int(R[0]), int(R[1]), int(R[2]), int(R[3])
                    m = np.linalg.norm(f2[Y0:Y1, X0:X1].astype(np.float32) - acc, axis=2) < 40
                    xx = np.where(m)[1]
                    xs.append(float(xx.mean() / max(1, X1 - X0)) if len(xx) > 15 else None)
                v = [x for x in xs if x is not None]
                item["acento_modo"] = ("palabra activa (se mueve)" if len(v) >= 3 and max(v) - min(v) > 0.25 else
                                       "palabra clave fija" if v else "intermitente")
                item["acento_x"] = [None if x is None else round(x, 2) for x in xs]
            if seg is not None:
                pm = person_mask(seg, fr) > 0.5
                X0, Y0, X1, Y1 = [int(v) for v in R]
                sub = pm[Y0:Y1, X0:X1]
                ov = float(sub.mean()) if sub.size else 0.0
                item["persona_superpuesta"] = round(ov, 3)
                if 0.03 < ov < 0.97:
                    fm = aux["fill_mask"]; cb = aux["crop_box"]
                    fmb = fm[Y0 - cb[1]:Y1 - cb[1], X0 - cb[0]:X1 - cb[0]]
                    if fmb.shape == sub.shape:
                        d_in = fmb[sub].mean() if sub.any() else 0; d_out = fmb[~sub].mean() if (~sub).any() else 0
                        item["detras_de_persona"] = bool(d_out > 0.02 and d_in < 0.3 * d_out)
                        item["densidad_tinta_sobre_persona"] = round(float(d_in), 3); item["densidad_tinta_fuera"] = round(float(d_out), 3)
                else:
                    item["detras_de_persona"] = False
                ys = np.where(pm.any(1))[0]
                if len(ys): item["cabeza_y_norm"] = round(ys.min() / meta["height"], 3)
        if near:
            first = next((w for w in near for t in toks[:1] if difflib.SequenceMatcher(None, t, w[2]).ratio() > 0.75), None)
            if first: item["adelanto_ms"] = int(round((first[0] - p["t0"]) * 1000))
        if recortes:
            x0, y0, x1, y1 = [int(v) for v in R]; h = y1 - y0
            cv2.imwrite(os.path.join(recortes, f"sub_{k:03d}.png"),
                        cv2.cvtColor(fr[max(0, y0 - h // 2):y1 + h // 2, max(0, x0 - h // 2):x1 + h // 2], cv2.COLOR_RGB2BGR))
            item["recorte"] = os.path.join(recortes, f"sub_{k:03d}.png")
        out.append(item)
    return out


def tiras(path, meta, items, out, n=6, cuadros=12):
    """Hojas de contacto a cuadro completo de las primeras `n` entradas de subtítulo (y de los textos no hablados):
    para mirar la animación (escala, rebote, desliza, palabra activa, atenuadas) en lugar de adivinarla."""
    from comun import sheet
    hechos = []
    for clase, sel in (("sub", [x for x in items if x["es_subtitulo"]]), ("graf", [x for x in items if not x["es_subtitulo"]])):
        for x in sel[:n]:
            R = x["caja_norm"]; H, W = meta["height"], meta["width"]
            x0, y0, x1, y1 = R[0] * W, R[1] * H, R[2] * W, R[3] * H; h = y1 - y0
            X0, Y0, X1, Y1 = int(max(0, x0 - 0.6 * h)), int(max(0, y0 - 0.9 * h)), int(min(W, x1 + 0.6 * h)), int(min(H, y1 + 0.9 * h))
            t = x.get("entrada", {}).get("t_aparece", x["t0"]) - 2 / meta["fps"]
            fr = [f[Y0:Y1, X0:X1] for f in frames(path, W, meta=meta, start=max(0, t), dur=cuadros / meta["fps"])]
            if not fr: continue
            p = os.path.join(out, f"tira_{clase}_{x['id']:03d}.jpg")
            sheet(fr, min(6, len(fr)), p, cell_w=min(300, X1 - X0), labels=[f"{x['texto'][:14]} f{k - 2:+d}" for k in range(len(fr))])
            x["tira"] = p; hechos.append(p)
    return hechos


def _moda(v):
    v = [x for x in v if x is not None]
    if not v: return None
    u, c = np.unique(np.array(v, dtype=object).astype(str), return_counts=True)
    return u[np.argmax(c)]


def _grupos_color(hexes, umbral=40):
    """Agrupa colores parecidos -> [(hex representativo, n)] ordenado por frecuencia."""
    G = []
    for h in hexes:
        c = np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], float)
        for g in G:
            if np.linalg.norm(g[0] / g[1] - c) < umbral: g[0] += c; g[1] += 1; break
        else: G.append([c, 1])
    G.sort(key=lambda g: -g[1])
    return [(hexc(g[0] / g[1]), g[1]) for g in G]


def resumen(items, meta):
    """Estilo de subtítulos agregado sobre todas las páginas que dicen lo que se oye."""
    S = [x for x in items if x["es_subtitulo"] and x["lineas"] <= 3 and x["palabras"] <= 8]
    if not S: return {"hay_subtitulos": False}
    rell = _grupos_color([x["colores"]["relleno"] for x in S if x["colores"].get("relleno")])
    acc = _grupos_color([x["colores"]["acento"] for x in S if x["colores"].get("acento")])
    resaltado = acc[0][0] if acc else (rell[1][0] if len(rell) > 1 and rell[1][1] >= 0.15 * len(S) else None)
    # relleno: el grupo más frecuente que no sea el resaltado (en páginas cortas la palabra activa domina el recorte)
    dist = lambda a, b: float(np.linalg.norm(np.array([int(a[i:i + 2], 16) - int(b[i:i + 2], 16) for i in (1, 3, 5)])))
    noacc = [r for r in rell if not resaltado or dist(r[0], resaltado) > 45]
    fill = (noacc[0][0] if noacc and noacc[0][1] >= 0.15 * len(S) else (rell[0][0] if rell else None))
    alto = float(np.median([x["alto_linea_px"] for x in S]))
    out = {"hay_subtitulos": True, "paginas": len(S),
           "y_centro_norm": round(float(np.median([x["y_centro_norm"] for x in S])), 4),
           "x_centro_norm": round(float(np.median([x["x_centro_norm"] for x in S])), 4),
           "alto_linea_px": round(alto, 1), "alto_linea_norm": round(alto / meta["height"], 4),
           "ancho_max_norm": round(float(np.percentile([x["ancho_norm"] for x in S], 90)), 3),
           "palabras_por_pagina": {"mediana": float(np.median([x["palabras"] for x in S])), "max": int(max(x["palabras"] for x in S))},
           "lineas_max": int(max(x["lineas"] for x in S)),
           "lineas_tipicas": int(round(float(np.median([x["lineas"] for x in S])))),
           "mayusculas": bool(np.median([x["mayusculas"] for x in S]) > 0.8),
           "relleno": fill, "resaltado": resaltado, "colores_relleno": rell[:4], "colores_acento": acc[:4],
           "modo_resaltado": _moda([x.get("acento_modo") for x in S]),
           "contorno": _moda([x["colores"].get("contorno") for x in S]),
           "contorno_px": (lambda m: None if m is None else int(float(m)))(_moda([x["colores"].get("contorno_px") for x in S])),
           "sombra": next((x["colores"]["sombra"] for x in S if x["colores"].get("sombra")), None),
           "caja": _moda([(x["colores"].get("caja") or {}).get("tipo") for x in S]),
           "caja_color": _moda([(x["colores"].get("caja") or {}).get("color") for x in S]),
           "caja_oscurece": round(float(np.median([x["colores"]["caja"].get("oscurece", 0) for x in S if x["colores"].get("caja")] or [0])), 2),
           "caja_frac": round(sum(1 for x in S if x["colores"].get("caja")) / len(S), 2),
           "entrada": _moda([x.get("entrada", {}).get("tipo") for x in S]),
           "entrada_cuadros": _moda([x.get("entrada", {}).get("cuadros") for x in S]),
           "salida": _moda([x.get("salida", {}).get("tipo") for x in S]),
           "revelado": _moda([x["revelado"] for x in S]),
           "duracion_pagina_s": round(float(np.median([x["t1"] - x["t0"] for x in S])), 2),
           "adelanto_ms": int(np.median([x["adelanto_ms"] for x in S if "adelanto_ms" in x])) if any("adelanto_ms" in x for x in S) else None,
           "detras_de_persona_frac": round(sum(1 for x in S if x.get("detras_de_persona")) / max(1, sum(1 for x in S if "detras_de_persona" in x)), 2)}
    out["detras_de_persona"] = out["detras_de_persona_frac"] >= 0.3
    out["otros_textos"] = [{"t0": x["t0"], "t1": x["t1"], "texto": x["texto"], "caja_norm": x["caja_norm"]} for x in items if not x["es_subtitulo"]][:60]
    return out


if __name__ == "__main__":
    import json
    ap = argparse.ArgumentParser()
    ap.add_argument("video"); ap.add_argument("salida")
    ap.add_argument("--palabras"); ap.add_argument("--fps-ocr", type=float, default=5); ap.add_argument("--recortes")
    ap.add_argument("--sin-persona", action="store_true")
    a = ap.parse_args()
    pal = json.load(open(a.palabras)) if a.palabras else None
    r = analizar(a.video, palabras=pal, fps_ocr=a.fps_ocr, recortes=a.recortes, detras=not a.sin_persona)
    meta = probe(a.video)
    if a.recortes: tiras(a.video, meta, r, a.recortes)
    R = resumen(r, meta)
    save_json({"resumen": R, "paginas": r}, a.salida)
    print(json.dumps({k: v for k, v in R.items() if k != "otros_textos"}, ensure_ascii=False))
    for x in r[:12]:
        print(x["t0"], x["t1"], x["es_subtitulo"], x["texto"][:40], x["colores"].get("relleno"), x["colores"].get("acento"),
              x.get("entrada", {}).get("tipo"), x.get("detras_de_persona"))
