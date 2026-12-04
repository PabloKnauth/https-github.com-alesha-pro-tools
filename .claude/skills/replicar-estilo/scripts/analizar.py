"""Analiza una referencia completa y propone su estilo de edición.
Uso: python3 analizar.py referencia.mp4 carpeta_salida [--prompt "nombres propios para Whisper"] [--publico ../../../../mi-reel/public]
Salida en carpeta_salida/:
  analisis.json   todo lo medido (cortes/cámara, subtítulos, sonido, formato)
  estilo.json     borrador del estilo para Replica.tsx (REVÍSALO con las hojas antes de aplicar)
  palabras.json   transcripción de la referencia
  hojas/          cortes.jpg, subtitulos.jpg, tiras de animación, efectos.jpg (para mirar con Read)
  sfx/            biblioteca de efectos extraídos (index.json + WAV)
"""
import argparse, json, os, shutil
import numpy as np
import cv2
from comun import probe, transcribe, save_json, frame_at, sheet, hexc
import cortes_camara, subtitulos, sonido, fuente


def familia(fid):
    return " ".join(w.capitalize() for w in fid.split("-"))


def rgba(hx, a):
    return "rgba(%d,%d,%d,%.2f)" % (int(hx[1:3], 16), int(hx[3:5], 16), int(hx[5:7], 16), a)


def cap_ratio(fpath):
    from PIL import ImageFont, Image, ImageDraw
    F = ImageFont.truetype(fpath, 200); im = Image.new("L", (400, 400)); ImageDraw.Draw(im).text((50, 50), "H", font=F, fill=255)
    ys = np.where(np.array(im).max(1) > 127)[0]
    return (ys.max() - ys.min() + 1) / 200


def proponer_estilo(A, meta, out, publico):
    S = A["subtitulos"]["resumen"]; C = A["camara"]; SO = A["sonido"]
    esc = 1920 / meta["height"] if meta["height"] else 1
    est = {"formato": {"ancho": 1080, "alto": 1920, "fps": 30, "ref": [meta["width"], meta["height"], meta["fps"]]}}
    sub = {"on": bool(S.get("hay_subtitulos")), "upper": bool(S.get("mayusculas", True)), "tracking": 1, "lineH": 1.08, "gap": 18,
           "fill": (S.get("relleno") or "#ffffff").upper(), "hi": (S.get("resaltado") or None),
           "hiMode": {"palabra activa (se mueve)": "activa", "palabra clave fija": "clave"}.get(S.get("modo_resaltado"), "ninguno"),
           "dim": 1.0, "y": S.get("y_centro_norm", 0.75), "maxW": min(0.92, (S.get("ancho_max_norm") or 0.8) + 0.08), "align": "center",
           "stroke": None, "shadow": None, "wordPop": 1.0, "wordEnter": "ninguna", "behind": bool(S.get("detras_de_persona")),
           "palabras_por_pagina": int(S.get("palabras_por_pagina", {}).get("mediana", 3) or 3), "lineas": int(S.get("lineas_tipicas") or round(np.median([p["lineas"] for p in A["subtitulos"]["paginas"] if p["es_subtitulo"]] or [1]))),
           "enter": {"kind": "corte", "frames": 4, "s0": 0.85, "dy0": 30, "bounce": False}, "exit": {"kind": "corte", "frames": 3}}
    if S.get("hi") is None and sub["hi"] is None: sub["hiMode"] = "ninguno"
    if S.get("contorno"): sub["stroke"] = {"color": S["contorno"], "px": round(float(S.get("contorno_px") or 3) * esc)}
    if S.get("sombra"): sub["shadow"] = {"color": "rgba(0,0,0,0.45)", "dx": round(S["sombra"]["dx"] * esc), "dy": round(S["sombra"]["dy"] * esc), "blur": round(8 * esc)}
    lh = S.get("alto_linea_px", 80) * esc
    caja = S.get("caja")
    if caja == "vidrio" and S.get("caja_frac", 0) >= 0.4:
        sub["box"] = {"kind": "vidrio", "color": rgba(S.get("caja_color", "#202430"), min(0.75, 0.3 + S.get("caja_oscurece", 0.2))), "radius": round(0.36 * lh),
                      "padX": round(0.36 * lh), "padY": round(0.18 * lh), "blur": 22, "border": "2px solid rgba(255,255,255,0.28)",
                      "shadow": "0 24px 60px rgba(0,0,0,0.28)"}
    elif caja in ("sólida", "translúcida") and S.get("caja_frac", 0) >= 0.4:
        sub["box"] = {"kind": "solida", "color": rgba(S.get("caja_color", "#000000"), 0.95 if caja == "sólida" else 0.6), "radius": round(0.2 * lh), "padX": round(0.3 * lh), "padY": round(0.12 * lh)}
    else:
        sub["box"] = {"kind": "ninguna", "color": "transparent", "radius": 0, "padX": 0, "padY": 0}
    ent = S.get("entrada") or ""
    if ent.startswith("pop"): sub["enter"] = {"kind": "pop", "frames": 6, "s0": 0.7, "dy0": 0, "bounce": True}
    elif ent.startswith("crece"): sub["enter"] = {"kind": "crece", "frames": 5, "s0": 0.8, "dy0": 0, "bounce": False}
    elif "desliza" in ent: sub["enter"] = {"kind": "desliza", "frames": 6, "s0": 1, "dy0": 40 if "abajo" in ent else -40, "bounce": False}
    elif "fundido" in ent: sub["enter"] = {"kind": "fundido", "frames": 4, "s0": 1, "dy0": 0, "bounce": False}
    elif "escritura" in ent: sub["enter"] = {"kind": "escritura", "frames": 8, "s0": 1, "dy0": 0, "bounce": False}
    if S.get("salida") == "desvanece": sub["exit"] = {"kind": "desvanece", "frames": 4}
    # tipografía: la mejor página de una línea con más letras
    font = {"family": "Anton", "weight": 400}
    # solo páginas de subtítulo de verdad: a la altura y con el alto de línea típicos (no textos de widgets)
    pags = [p for p in A["subtitulos"]["paginas"] if p["es_subtitulo"] and p["lineas"] == 1 and p.get("recorte")
            and abs(p["y_centro_norm"] - S.get("y_centro_norm", 0)) < 0.03 and abs(p["alto_linea_px"] / S.get("alto_linea_px", 1) - 1) < 0.2]
    pags.sort(key=lambda p: -len(p["texto"]))
    cols = [c for c in (S.get("relleno"), S.get("resaltado")) if c]
    for p in pags[:3]:
        im = cv2.cvtColor(cv2.imread(p["recorte"]), cv2.COLOR_BGR2RGB)
        txt = p["texto"].upper() if sub["upper"] else p["texto"]
        r = fuente.identificar(im, txt, colores=cols)
        if r:
            A.setdefault("fuente_candidatas", []).append({"texto": txt, "top": r})
    votos = {}
    for c in A.get("fuente_candidatas", []):
        for k, (fid, w, sc, det) in enumerate(c["top"][:3]): votos[(fid, w)] = votos.get((fid, w), 0) + (3 - k) + sc
    if votos:
        fid, w = max(votos, key=votos.get)
        fp = fuente.archivo_fuente(fid, w)
        dst = os.path.join(publico, "replica", "fonts"); os.makedirs(dst, exist_ok=True)
        shutil.copy(fp, os.path.join(dst, os.path.basename(fp)))
        font = {"family": familia(fid), "weight": w, "src": f"replica/fonts/{os.path.basename(fp)}"}
        # tamaño: altura de mayúscula medida / proporción de mayúscula de la fuente
        alto = [c["top"][0][3].get("alto_tinta_px") for c in A["fuente_candidatas"] if c["top"][0][3].get("alto_tinta_px")]
        sub["size_por_mayuscula"] = int(round(np.median(alto) * esc / cap_ratio(fp))) if alto else None
    # tamaño: la caja del OCR mide ≈ 0.95 × font-size (calibrado midiendo nuestros renders); más estable que la mayúscula
    sub["size"] = int(round(lh / 0.95))
    sub["font"] = font
    est["sub"] = sub
    # cámara
    tomas = C["tomas"]; cortes = C["cortes"]
    saltos = [c for c in cortes if c["tipo"] == "salto" and c.get("zoom_relativo")]
    rel = [abs(np.log(c["zoom_relativo"])) for c in saltos]
    mov = [m for s in tomas for m in s["movimientos_zoom"]]
    golpes = [g for s in tomas for g in s["golpes_zoom"]]
    est["camara"] = {
        "cambio_encuadre_en_cortes": round(float(np.exp(np.median(rel))), 3) if rel else 1.0,
        "frac_cortes_con_cambio": round(sum(1 for r in rel if r > 0.03) / max(1, len(cortes)), 2),
        "movimientos_por_10s": round(len(mov) * 10 / meta["duration"], 2),
        "movimiento_ratio": round(float(np.median([abs(m["ratio"] - 1) for m in mov])) + 1, 3) if mov else 1.0,
        "movimiento_dur_s": round(float(np.median([m["dur"] for m in mov])), 2) if mov else 0.5,
        "golpes_por_10s": round(len(golpes) * 10 / meta["duration"], 2),
        "golpe_ratio": round(float(np.median([abs(g["ratio"] - 1) for g in golpes])) + 1, 3) if golpes else 1.0,
        "temblor_px": round(float(np.median([s["temblor_px"] for s in tomas])) * esc, 2),
        "deriva_pct_s": round(float(np.median([s["zoom_vel_pct_s"] for s in tomas if s["dur"] > 1.0] or [0])), 2),
        "toma_mediana_s": C["resumen"]["toma_mediana_s"], "cortes_por_10s": C["resumen"]["cortes_por_10s"]}
    est["shake"] = est["camara"]["temblor_px"] if est["camara"]["temblor_px"] > 1.2 else 0
    est["drift"] = max(0.0, est["camara"]["deriva_pct_s"] / 100) if est["camara"]["deriva_pct_s"] > 0.3 else 0
    fl = C["destellos"]
    est["flash"] = {"color": "#ffffff", "frames": int(np.median([f["frames"] for f in fl])) if fl else 3, "opacity": 0.85} if fl else None
    est["destellos_en_cortes"] = round(sum(1 for f in fl if any(abs(f["t"] - c["t"]) < 0.15 for c in cortes)) / max(1, len(cortes)), 2)
    # sonido
    ev = SO["eventos"]
    pages = [p for p in A["subtitulos"]["paginas"] if p["es_subtitulo"]]
    def frac_con(ts, cls=None, tol=0.1):
        if not ts: return 0, None
        hits = [min(ev, key=lambda e: abs(e["t_pico"] - t)) for t in ts] if ev else []
        hits = [h for h, t in zip(hits, ts) if abs(h["t_pico"] - t) < tol and not h.get("dudoso")]
        if not hits: return 0, None
        cl = max(set(h["clase"] for h in hits), key=lambda c: sum(1 for h in hits if h["clase"] == c))
        return round(len(hits) / len(ts), 2), cl
    fc, clc = frac_con([c["t"] for c in cortes], tol=0.15)
    fp_, clp = frac_con([p["t0"] for p in pages], tol=0.12)
    est["sfx"] = {"biblioteca": os.path.join(out, "sfx"), "en_cortes": {"frac": fc, "clase": clc},
                  "en_paginas": {"frac": fp_, "clase": clp}, "por_10s": SO["por_10s"],
                  "nivel_vs_voz_db": SO.get("nivel_efectos_vs_voz_db"), "tecleo": SO["tecleo"],
                  "conteo": SO["conteo"]}
    est["musica"] = SO["musica"]; est["sonoridad"] = SO["sonoridad"]
    return est


def hojas(path, meta, A, d):
    os.makedirs(d, exist_ok=True)
    cs = A["camara"]["cortes"][:24]
    ims, lab = [], []
    for c in cs:
        for dt, nm in ((-2 / meta["fps"], "antes"), (1 / meta["fps"], "después")):
            f = frame_at(path, c["t"] + dt, width=240, meta=meta)
            if f is not None: ims.append(f); lab.append(f"{c['t']:.2f} {nm} {c['tipo']}")
    sheet(ims, 6, os.path.join(d, "cortes.jpg"), 180, lab)
    # una muestra por cada 2 s para ver el look general (gráficos, títulos, stickers)
    ims, lab = [], []
    for t in np.arange(0.5, meta["duration"], max(1.0, meta["duration"] / 24)):
        f = frame_at(path, t, width=270, meta=meta)
        if f is not None: ims.append(f); lab.append(f"{t:.1f}s")
    sheet(ims, 6, os.path.join(d, "general.jpg"), 200, lab)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video"); ap.add_argument("salida"); ap.add_argument("--prompt")
    ap.add_argument("--publico", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", "mi-reel", "public"))
    ap.add_argument("--palabras", help="transcripción ya hecha (json [[t0,t1,palabra,prob]])")
    ap.add_argument("--reusar", action="store_true", help="reusar analisis.json (rehace solo cámara, estilo y hojas)")
    a = ap.parse_args()
    os.makedirs(a.salida, exist_ok=True)
    meta = probe(a.video)
    if a.reusar and os.path.exists(os.path.join(a.salida, "analisis.json")):
        A = json.load(open(os.path.join(a.salida, "analisis.json")))
        A["camara"] = cortes_camara.analizar(a.video, meta); A.pop("fuente_candidatas", None)
        est = proponer_estilo(A, meta, a.salida, os.path.abspath(a.publico)); hojas(a.video, meta, A, os.path.join(a.salida, "hojas"))
        save_json(A, os.path.join(a.salida, "analisis.json")); save_json(est, os.path.join(a.salida, "estilo.json"))
        print(json.dumps({k: est[k] for k in ("sub", "camara")}, ensure_ascii=False, default=str)[:2500]); return
    print("1/5 transcripción…", flush=True)
    pal = json.load(open(a.palabras)) if a.palabras else transcribe(a.video, prompt=a.prompt)
    save_json(pal, os.path.join(a.salida, "palabras.json"))
    print("2/5 cortes y cámara…", flush=True)
    C = cortes_camara.analizar(a.video, meta)
    print("3/5 subtítulos…", flush=True)
    hd = os.path.join(a.salida, "hojas")
    P = subtitulos.analizar(a.video, meta, pal, recortes=hd)
    subtitulos.tiras(a.video, meta, P, hd)
    print("4/5 sonido…", flush=True)
    SO = sonido.analizar(a.video, pal, C["cortes"], os.path.join(a.salida, "sfx"))
    A = {"formato": meta, "camara": C, "subtitulos": {"resumen": subtitulos.resumen(P, meta), "paginas": P}, "sonido": SO}
    print("5/5 estilo y hojas…", flush=True)
    save_json(A, os.path.join(a.salida, "analisis.json"))  # antes del estilo: si algo falla, se rehace con --reusar
    est = proponer_estilo(A, meta, a.salida, os.path.abspath(a.publico))
    hojas(a.video, meta, A, hd)
    save_json(A, os.path.join(a.salida, "analisis.json")); save_json(est, os.path.join(a.salida, "estilo.json"))
    print(json.dumps({k: est[k] for k in ("sub", "camara", "sfx")}, ensure_ascii=False, default=str)[:3000])


if __name__ == "__main__":
    main()
