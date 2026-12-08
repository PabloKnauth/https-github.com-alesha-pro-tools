"""Aplica un estilo medido (estilo.json de analizar.py) a TU material: prepara el clip, transcribe, arma páginas de
subtítulos, plan de cámara, destellos, efectos de sonido y la mezcla; escribe props para Replica.tsx y (con --render) renderiza.
Uso: python3 aplicar.py estilo.json clip.mp4 carpeta_salida [--nombre v1] [--palabras words.json] [--prompt "..."]
                         [--voz voz_limpia.wav] [--render] [--clave "palabra1,palabra2"]
Los cortes del clip se respetan (no recorta pausas); la cámara, los subtítulos y los efectos siguen los patrones medidos.
"""
import argparse, json, os, re, shutil, subprocess
import numpy as np
import cv2
from comun import probe, hdr_filter, transcribe, save_json, frame_at, seg_model, person_mask
import cortes_camara

AQUI = os.path.dirname(os.path.abspath(__file__))
REEL = os.path.normpath(os.path.join(AQUI, "..", "..", "..", "..", "mi-reel"))
LUT = os.path.join(REEL, "sfx", "luts", "iphone_hlg2sdr.cube")
CHROME = "/opt/pw-browsers/chromium_headless_shell-1243/chrome-headless-shell-linux64/chrome-headless-shell"


def preparar(src, dst, W=1080, H=1920, fps=30):
    meta = probe(src)
    vf = hdr_filter(meta, LUT) + f"scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H},fps={fps}"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", src, "-vf", vf, "-c:v", "libx264", "-crf", "6", "-preset", "slow",
                    "-pix_fmt", "yuv420p", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
                    "-c:a", "pcm_s16le", "-ar", "48000", dst], check=True)
    return probe(dst)


def ancho_texto(font_path, size, txt, tracking=0):
    from PIL import ImageFont
    try: F = ImageFont.truetype(font_path, size)
    except OSError: return len(txt) * size * 0.55
    return F.getlength(txt) + tracking * len(txt)


def paginas(words, sub, font_path, W=1080, min_escala=0.8):
    """Agrupa palabras en páginas: N palabras (medido), corta en puntuación o pausa > 0.3 s. Si la página no cabe en una línea,
    primero reduce SU tamaño hasta `min_escala` (como hacen las plantillas que ajustan la letra al largo) y solo después la parte."""
    n = max(1, sub.get("palabras_por_pagina", 3)); lines = max(1, sub.get("lineas", 1))
    maxw = sub["maxW"] * W - 2 * sub["box"].get("padX", 0)
    up = sub.get("upper", True); base = sub["size"]
    def ancho(items, size):
        t = " ".join(x["text"] for x in items); t = t.upper() if up else t
        return ancho_texto(font_path, size, t, sub.get("tracking", 0)) + sub.get("gap", 18) * (len(items) - 1)
    def cabe(items):
        return lines > 1 or ancho(items, base * min_escala) <= maxw
    out, cur = [], []
    def cierra():
        if not cur: return
        size = base
        if lines == 1:
            while ancho(cur, size) > maxw and size > base * min_escala: size -= 1
            out.append({"t0": cur[0]["t0"], "t1": cur[-1]["t1"] + 0.35, "lines": [list(cur)], **({"size": size} if size != base else {})})
        else:
            ls, ln = [], []
            for w in cur:
                if ln and ancho(ln + [w], base) > maxw: ls.append(ln); ln = []
                ln.append(w)
            if ln: ls.append(ln)
            out.append({"t0": cur[0]["t0"], "t1": cur[-1]["t1"] + 0.35, "lines": ls})
        cur.clear()
    for k, w in enumerate(words):
        txt = re.sub(r"[.,;:!?¡¿\"“”]", "", w[2]).strip()
        if not txt: continue
        item = {"t0": round(w[0], 3), "t1": round(w[1], 3), "text": txt}
        if cur and (len(cur) >= n * lines or not cabe(cur + [item])): cierra()
        cur.append(item)
        nxt = words[k + 1] if k + 1 < len(words) else None
        if re.search(r"[.,;:!?]$", w[2]) or (nxt and nxt[0] - w[1] > 0.3): cierra()
    cierra()
    for a, b in zip(out, out[1:]): a["t1"] = min(a["t1"], b["t0"])
    return out


_SEG = []


def cara(clip, t, meta):
    """Centro aproximado de la cabeza (en %) en el instante t con la máscara de persona: parte alta de la silueta.
    Sin persona, el centro-alto del cuadro."""
    f = frame_at(clip, t, width=360, meta=meta)
    if f is None: return 50, 40
    if not _SEG: _SEG.append(seg_model())
    m = person_mask(_SEG[0], f) > 0.5
    ys = np.where(m.any(1))[0]
    if len(ys) < 10: return 50, 40
    top = ys.min(); alto = ys.max() - top
    banda = m[top:top + max(4, int(0.18 * alto))]
    xs = np.where(banda)[1]
    cy = top + 0.09 * alto
    return round(float(xs.mean()) / f.shape[1] * 100, 1), round(float(cy) / f.shape[0] * 100, 1)


def esquivar_cara(clip, meta, pages, sub, H=1920):
    """Si el bloque del subtítulo taparía la cabeza (máscara u2net), lo baja al pecho; la referencia lo pone al centro,
    pero cuando la persona se acerca a cámara la cara queda ahí. Devuelve cuántas páginas se movieron."""
    if not _SEG: _SEG.append(seg_model())
    n = 0
    for p in pages:
        f = frame_at(clip, (p["t0"] + p["t1"]) / 2, width=270, meta=meta)
        if f is None: continue
        m = person_mask(_SEG[0], f) > 0.5
        ys = np.where(m.any(1))[0]
        if len(ys) < 10: continue
        top = ys.min() / m.shape[0]; alto = (ys.max() - ys.min()) / m.shape[0]
        # alto de la cabeza ≈ 1.4 × su ancho (medido 4 % por debajo de la coronilla); en primeros planos la silueta
        # está cortada por el cuadro y el 20 % del alto visible se queda corto
        r = m[min(m.shape[0] - 1, ys.min() + int(0.04 * m.shape[0]))]; xs = np.where(r)[0]
        ancho = (xs.max() - xs.min()) / m.shape[1] if len(xs) > 1 else 0
        cab_h = max(0.07, 0.2 * alto, 1.4 * ancho * m.shape[1] / m.shape[0])
        cab0, cab1 = top - 0.01, top + cab_h + 0.02                     # banda de la cabeza (norm)
        lines = p["lines"]
        hh = sum(sub["size"] * (sub.get("keyScale", 1) if any(w.get("key") for w in l) else 1) * sub.get("lineH", 1) for l in lines) / H / 2
        y = sub["y"]
        if y + hh > cab0 and y - hh < cab1:
            p["y"] = round(min(0.82, cab1 + hh + 0.025), 3); n += 1
    return n


def plan_camara(clip, meta, cortes, pages, cam, est):
    dur = meta["duration"]
    Z = []
    s_alt = cam.get("cambio_encuadre_en_cortes", 1.0)
    alterna = cam.get("frac_cortes_con_cambio", 0) >= 0.3 and s_alt > 1.02
    bounds = [0.0] + [c["t"] for c in cortes] + [dur]
    for k, (a, b) in enumerate(zip(bounds, bounds[1:])):
        fx, fy = cara(clip, min(b - 0.05, a + 0.3), meta)
        s = (s_alt if (alterna and k % 2 == 1) else 1.0)
        Z.append({"t": round(a, 3), "s": round(s, 3), "x": fx, "y": fy, "ease": 0})
    # movimientos suaves (acercamientos) repartidos en inicios de página dentro de tomas largas
    nmov = int(round(cam.get("movimientos_por_10s", 0) * dur / 10))
    if nmov:
        cand = [p["t0"] for p in pages if all(not (c["t"] - 0.4 < p["t0"] < c["t"] + 0.6) for c in cortes)]
        sel = [cand[int(i)] for i in np.linspace(0, len(cand) - 1, min(nmov, len(cand)))] if cand else []
        for t in sel:
            base = max([q for q in Z if q["t"] <= t], key=lambda q: q["t"])
            r = cam.get("movimiento_ratio", 1.08)
            s = base["s"] * r if base["s"] * r <= 1.35 else base["s"] / r
            Z.append({"t": round(t, 3), "s": round(s, 3), "x": base["x"], "y": base["y"], "ease": cam.get("movimiento_dur_s", 0.5), "curve": "suave"})
    ng = int(round(cam.get("golpes_por_10s", 0) * dur / 10))
    if ng:
        cand = [p["t0"] for p in pages]
        for t in [cand[int(i)] for i in np.linspace(0, len(cand) - 1, min(ng, len(cand)))]:
            base = max([q for q in Z if q["t"] <= t], key=lambda q: q["t"])
            Z.append({"t": round(t, 3), "s": round(base["s"] * cam.get("golpe_ratio", 1.1), 3), "x": base["x"], "y": base["y"], "ease": 0.1, "curve": "rapida"})
    Z.sort(key=lambda q: q["t"])
    return Z


EXTRA = []


def plan_sfx(est, cortes, pages, dur):
    S = est.get("sfx") or {}
    lib = S.get("biblioteca")
    if not lib or not os.path.exists(os.path.join(lib, "index.json")): return None
    idx = json.load(open(os.path.join(lib, "index.json")))
    def archivo(cl, k=0):
        xs = sorted([n for n, v in idx.items() if v["clase"] == cl], key=lambda n: -idx[n].get("usos", 1))
        return xs[k % len(xs)] if xs else None
    db = S.get("nivel_vs_voz_db") or -12
    ev = []
    ec = S.get("en_cortes", {})
    if ec.get("clase") and ec.get("frac", 0) >= 0.3:
        for k, c in enumerate(cortes):
            if (k * ec["frac"]) % 1 + ec["frac"] >= 1 or ec["frac"] >= 0.8:
                f = archivo(ec["clase"], k)
                if f: ev.append({"t": c["t"], "archivo": f, "db": db, "alinear": "pico", "motivo": "corte"})
    ep = S.get("en_paginas", {})
    if ep.get("clase") and ep.get("frac", 0) >= 0.3:
        step = max(1, int(round(1 / ep["frac"])))
        for k, p in enumerate(pages[::step]):
            if any(abs(e["t"] - p["t0"]) < 0.12 for e in ev): continue
            f = archivo(ep["clase"], k)
            if f: ev.append({"t": p["t0"], "archivo": f, "db": db, "alinear": "inicio", "motivo": "página"})
    eg = S.get("en_grupos", {})
    if eg.get("clase"):
        for k, p in enumerate([p for p in pages if len(p["lines"]) > 1]):
            if any(abs(e["t"] - p["t0"]) < 0.15 for e in ev): continue
            f = archivo(eg["clase"], k)
            if f: ev.append({"t": p["t0"], "archivo": f, "db": eg.get("db", db), "alinear": "inicio", "motivo": "grupo"})
    for e in EXTRA:  # efectos puestos a mano (p. ej. dinero en golpes al bolsillo): {"t", "archivo", "db", "alinear"}
        ev.append({"alinear": "inicio", "db": db, "motivo": "extra", **e})
    return {"biblioteca": lib, "eventos": sorted(ev, key=lambda e: e["t"]), "duracion": dur}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("estilo"); ap.add_argument("clip"); ap.add_argument("salida")
    ap.add_argument("--nombre", default="v1"); ap.add_argument("--palabras"); ap.add_argument("--prompt")
    ap.add_argument("--voz", help="voz ya limpia (wav); si no, la del clip"); ap.add_argument("--render", action="store_true")
    ap.add_argument("--sfx-extra", help="json con efectos a mano [{t, archivo, db, alinear}] de la biblioteca del estilo")
    ap.add_argument("--clave", help="palabras a resaltar si el estilo usa palabra clave")
    ap.add_argument("--paginas", help="páginas ya armadas (json de RPage), p. ej. tipografía de dos niveles curada a mano")
    ap.add_argument("--uniones", help="json con los tiempos de las uniones de edición (cortes invisibles para el detector)")
    ap.add_argument("--musica", help="pista de fondo (wav) libre de derechos"); ap.add_argument("--musica-db", type=float, default=-10.0,
                    help="nivel de la música respecto al p90 de la voz (medido en la referencia)")
    ap.add_argument("--esquivar-cara", action="store_true", help="baja el subtítulo al pecho si taparía la cara")
    ap.add_argument("--limpiar-voz", action="store_true", help="paso alto + reducción de ruido leve + compresión suave")
    a = ap.parse_args()
    if a.sfx_extra: EXTRA.extend(json.load(open(a.sfx_extra)))
    est = json.load(open(a.estilo)); sub = est["sub"]
    os.makedirs(a.salida, exist_ok=True)
    pub = os.path.join(REEL, "public", "replica", a.nombre); os.makedirs(pub, exist_ok=True)
    clip = os.path.join(pub, "clip.mp4")
    print("1/6 preparando clip…", flush=True)
    meta = preparar(a.clip, clip)
    print("2/6 transcribiendo…", flush=True)
    words = json.load(open(a.palabras)) if a.palabras else transcribe(clip, prompt=a.prompt)
    save_json(words, os.path.join(a.salida, "palabras.json"))
    low = [w for w in words if w[3] < 0.5]
    if low: print("  revisar (prob < 0.5):", ", ".join(f"{w[2]}@{w[0]:.1f}" for w in low[:20]))
    font_path = os.path.join(REEL, "public", sub["font"]["src"]) if sub["font"].get("src") else None
    print("3/6 páginas de subtítulos…", flush=True)
    pages = json.load(open(a.paginas)) if a.paginas else paginas(words, sub, font_path)
    if sub.get("hiMode") == "clave" and not a.paginas:
        claves = set(x.strip().lower() for x in (a.clave or "").split(",") if x.strip())
        for p in pages:
            ws = [w for l in p["lines"] for w in l]
            hit = [w for w in ws if w["text"].lower() in claves] or ([max(ws, key=lambda w: len(w["text"]))] if not claves else [])
            for w in hit[:1]: w["key"] = True
    if a.esquivar_cara and sub.get("sinCara"): print("   sin cara (POV): no se esquiva")  # la mano se confunde con una cara
    elif a.esquivar_cara: print(f"   {esquivar_cara(clip, meta, pages, sub)} páginas bajadas para no tapar la cara")
    print("4/6 cortes y cámara…", flush=True)
    C = cortes_camara.analizar(clip, meta)
    if a.uniones:
        for t in json.load(open(a.uniones)):
            if all(abs(c["t"] - t) > 0.2 for c in C["cortes"]): C["cortes"].append({"t": round(t, 3), "union": True})
        C["cortes"].sort(key=lambda c: c["t"])
    Z = plan_camara(clip, meta, C["cortes"], pages, est.get("camara", {}), est)
    flashes = [c["t"] for c in C["cortes"]] if est.get("flash") and est.get("destellos_en_cortes", 0) >= 0.3 else []
    matte = None
    if sub.get("behind"):
        print("   recorte de persona (subtítulos detrás)…", flush=True)
        import matte as M
        matte = os.path.join(pub, "persona.webm"); M.matte(clip, matte)
    print("5/6 efectos y mezcla…", flush=True)
    plan = plan_sfx(est, C["cortes"], pages, meta["duration"])
    voz = a.voz
    if not voz:
        voz = os.path.join(a.salida, "voz.wav")
        af = ["-af", "highpass=f=80,afftdn=nr=8:nf=-45,acompressor=threshold=-20dB:ratio=2.5:attack=8:release=120:makeup=2"] if a.limpiar_voz else []
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", clip, "-vn", *af, "-ac", "2", "-ar", "48000", voz], check=True)
    if a.musica:
        # música bajo la voz al nivel medido en la referencia, con compresión de lado (se abre en los huecos)
        import mezclar as MZ
        v = MZ.leer(voz); g_m = 10 ** ((20 * np.log10(np.percentile(MZ.env5(v.mean(1) if v.ndim > 1 else v), 90) + 1e-9)
                                        + a.musica_db - 20 * np.log10(np.percentile(MZ.env5(MZ.leer(a.musica).mean(1)), 90) + 1e-9)) / 20)
        vm = os.path.join(a.salida, "voz_musica.wav"); dur0 = probe(clip)["duration"]
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", voz, "-i", a.musica, "-filter_complex",
                        f"[1:a]atrim=0:{dur0 + 0.05:.3f},volume={g_m:.4f},afade=t=out:st={max(0, dur0 - 1.2):.3f}:d=1.2[m];"
                        "[0:a]asplit[v1][v2];[m][v2]sidechaincompress=threshold=0.03:ratio=3:attack=20:release=350[md];"
                        "[v1][md]amix=inputs=2:normalize=0:duration=first[o]", "-map", "[o]", "-ar", "48000", vm], check=True)
        voz = vm
    mezcla = os.path.join(a.salida, "mezcla.wav")
    import mezclar
    if plan:
        save_json(plan, os.path.join(a.salida, "plan_sfx.json"))
        snd = est.get("sonoridad", {})
        mezclar.mezclar(voz, plan, mezcla, snd.get("lufs", -14), snd.get("true_peak", -1.2))
    else:
        shutil.copy(voz, mezcla)
    dur = round(meta["duration"], 3)
    E = {"sub": sub, "flash": est.get("flash"), "shake": est.get("shake", 0), "drift": est.get("drift", 0),
         "grade": est.get("grade"), "vignette": est.get("vignette"), "grain": est.get("grain")}
    props = {"video": f"replica/{a.nombre}/clip.mp4", "matte": f"replica/{a.nombre}/persona.webm" if matte else None,
             "duration": dur, "clipDur": dur, "pages": pages, "zooms": Z, "flashes": flashes, "texts": est.get("textos", []), "estilo": E}
    pp = os.path.join(a.salida, "props.json"); save_json(props, pp)
    out_v = os.path.join(a.salida, f"{a.nombre}_video.mp4"); out = os.path.join(a.salida, f"{a.nombre}.mp4")
    cmd = ["npx", "remotion", "render", "src/index.ts", "Replica", out_v, f"--props={pp}", f"--browser-executable={CHROME}",
           "--color-space=bt709", "--image-format=png", "--crf=12", "--x264-preset=slow", "--concurrency=2"]
    mux = ["ffmpeg", "-y", "-v", "error", "-i", out_v, "-i", mezcla, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-shortest", out]
    print(f"{len(pages)} páginas, {len(Z)} keyframes de cámara, {len(C['cortes'])} cortes, {len(flashes)} destellos, "
          f"{len(plan['eventos']) if plan else 0} efectos")
    if a.render:
        print("6/6 renderizando…", flush=True)
        subprocess.run(cmd, cwd=REEL, check=True); subprocess.run(mux, check=True); print(out)
    else:
        print("render:", " ".join(cmd), f"\n(en {REEL})\nmux:", " ".join(mux))


if __name__ == "__main__":
    main()
