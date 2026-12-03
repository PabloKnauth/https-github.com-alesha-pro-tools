"""Persona recortada con alfa (webm VP9 yuva420p) cuadro por cuadro, para poner subtítulos DETRÁS del sujeto.
u2net_human_seg + suavizado temporal (sin parpadeo) + borde suavizado. Mismo tamaño y fps que el clip.
Uso: python3 matte.py clip.mp4 salida.webm [--suavizado 0.55] [--borde 2] [--umbral 0.5]
"""
import argparse, subprocess
import numpy as np
import cv2
from comun import probe, frames, seg_model, person_mask


def matte(src, out, alpha_ema=0.55, borde=2, umbral=0.5):
    meta = probe(src)
    W, H, fps = meta["width"], meta["height"], meta["fps"]
    seg = seg_model()
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-",
                          "-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p", "-b:v", "0", "-crf", "18", "-row-mt", "1", "-deadline", "good",
                          "-cpu-used", "4", "-auto-alt-ref", "0", out], stdin=subprocess.PIPE)
    prev = None; n = 0
    for f in frames(src, W, meta=meta):
        m = person_mask(seg, f)
        # contraste: u2net da bordes blandos; los apretamos alrededor del umbral y luego suavizamos un poco
        m = np.clip((m - umbral) * 4 + 0.5, 0, 1)
        prev = m if prev is None else alpha_ema * m + (1 - alpha_ema) * prev
        a = prev
        if borde: a = cv2.GaussianBlur(a, (0, 0), borde)
        rgba = np.dstack([f, (a * 255).astype(np.uint8)])
        p.stdin.write(rgba.tobytes()); n += 1
    p.stdin.close(); p.wait()
    return n


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("clip"); ap.add_argument("salida")
    ap.add_argument("--suavizado", type=float, default=0.55); ap.add_argument("--borde", type=float, default=2)
    ap.add_argument("--umbral", type=float, default=0.5)
    a = ap.parse_args()
    print(matte(a.clip, a.salida, a.suavizado, a.borde, a.umbral), "cuadros")
