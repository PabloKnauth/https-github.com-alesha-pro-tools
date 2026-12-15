#!/usr/bin/env python3
"""B-roll del almacén (Vestidos Pinky) con MOVIMIENTO real y a 1080x1920.

    python3 -I pinky_stock.py STOCK_DIR OUT_DIR s7251 [s7245 ...] [--len 4.0] [--near 3.5]

El cliente veía los cortes de 2,6 s (720p, tramos casi quietos) "como fotos". Para cada IMG_xxxx.MOV del iPhone (HDR HLG):
1. Ubica dónde empezaba el corte anterior (OUT_DIR/sXXXX.mp4, si existe) para conservar el contenido elegido.
2. Mide el movimiento de cámara (correlación de fase entre cuadros, px/cuadro) y elige la ventana de --len s con más
   movimiento suave (sin sacudidas) a menos de --near s del corte anterior.
3. Exporta con la LUT HLG->SDR del repo a 1080x1920, 30 fps, CRF 16 (reemplaza OUT_DIR/sXXXX.mp4; el viejo queda en .old.mp4).
"""
import argparse, os, subprocess, sys
import numpy as np, cv2

ap = argparse.ArgumentParser()
ap.add_argument("stock"); ap.add_argument("out"); ap.add_argument("ids", nargs="+")
ap.add_argument("--len", type=float, default=4.0); ap.add_argument("--near", type=float, default=3.5)
a = ap.parse_args()
LUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "luts", "iphone_hlg2sdr.cube")
TONE = (f"scale=in_color_matrix=bt2020:in_range=tv:out_range=pc,format=gbrp16le,lut3d={LUT},"
        "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p")
FPS = 15; SW, SH = 144, 256

def gray(src, extra=""):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-vf", f"fps={FPS},scale={SW}:{SH}{extra},format=gray", "-f", "rawvideo", "-"],
                       capture_output=True)
    return np.frombuffer(r.stdout, np.uint8).reshape(-1, SH, SW).astype(np.float32)

for sid in a.ids:
    src = f"{a.stock}/IMG_{sid[1:]}.MOV"; dst = f"{a.out}/{sid}.mp4"
    g = gray(src); n = len(g); dur = n / FPS
    win = cv2.createHanningWindow((SW, SH), cv2.CV_32F)
    mv = np.zeros(n)
    for i in range(1, n):
        (dx, dy), _ = cv2.phaseCorrelate(g[i - 1] * win / 255, g[i] * win / 255, win)
        mv[i] = min(np.hypot(dx, dy), 12.0)
    old = 0.0
    if os.path.exists(dst):
        f0 = gray(dst)[0]
        old = float(np.argmin([np.abs(x - f0).mean() for x in g])) / FPS
    L = int(a.len * FPS); best, bs = 0, -1e9
    for s in range(0, max(1, n - L)):
        t = s / FPS
        if abs(t - old) > a.near: continue
        w = mv[s:s + L]
        score = np.clip(w, 0, 3.5).mean() - 0.5 * np.std(np.diff(w)) - 6.0 * (w > 5.5).mean()   # paneo continuo y nítido, sin barridos borrosos
        if score > bs: bs, best = score, s
    t0 = best / FPS
    if os.path.exists(dst) and not os.path.exists(dst[:-4] + ".old.mp4"): os.rename(dst, dst[:-4] + ".old.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t0:.3f}", "-t", f"{a.len:.3f}", "-i", src, "-an", "-vf",
                    f"{TONE},scale=1080:1920:flags=lanczos,fps=30", "-c:v", "libx264", "-crf", "16", "-preset", "medium", "-g", "30",
                    "-pix_fmt", "yuv420p", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", dst], check=True)
    print(f"{sid}: antes {old:.1f}s -> {t0:.1f}s (de {dur:.1f}s), movimiento {np.median(mv[best:best + L]):.2f} px/cuadro "
          f"(antes {np.median(mv[int(old * FPS):int(old * FPS) + int(2.6 * FPS)]):.2f})", flush=True)
