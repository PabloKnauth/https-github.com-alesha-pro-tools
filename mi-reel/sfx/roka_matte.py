#!/usr/bin/env python3
"""Matte de persona con borde ajustado al cabello (u2net + filtro guiado) para texto DETRÁS de la persona.

    python3 -I roka_matte.py clip.mp4 salida.webm [--solo-izq A-B,C-D] [--radio 10] [--eps 1e-3]

Diferencias con replicar-estilo/scripts/matte.py:
- Filtro guiado (con la imagen como guía): el borde se pega al pelo real, sin la "burbuja" redonda de u2net que
  tapaba letras con pared de fondo (Moto Roka v2, cabeza del mecánico).
- Se quitan manchas sueltas (componentes chicas).
- --solo-izq: en esos tramos (s) solo cuenta la persona de la izquierda; la de la derecha queda DETRÁS del texto
  (su cabeza agachada no corta las letras).
"""
import argparse, subprocess, sys
import numpy as np, cv2
sys.path.insert(0, "/home/user/https-github.com-alesha-pro-tools/.claude/skills/replicar-estilo/scripts")
from comun import probe, frames, seg_model, person_mask

ap = argparse.ArgumentParser()
ap.add_argument("clip"); ap.add_argument("out")
ap.add_argument("--solo-izq", default="")
ap.add_argument("--radio", type=int, default=10)
ap.add_argument("--eps", type=float, default=1e-3)
ap.add_argument("--suavizado", type=float, default=0.6)
a = ap.parse_args()
tramos = [tuple(map(float, x.split("-"))) for x in a.solo_izq.split(",") if x]


def guided(I, p, r, eps):
    box = lambda x: cv2.boxFilter(x, -1, (2 * r + 1, 2 * r + 1))
    mI, mp = box(I), box(p)
    cov = box(I * p) - mI * mp
    var = box(I * I) - mI * mI
    A = cov / (var + eps); b = mp - A * mI
    return box(A) * I + box(b)


meta = probe(a.clip)
W, H, fps = meta["width"], meta["height"], meta["fps"]
seg = seg_model()
pr = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-",
                       "-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p", "-b:v", "0", "-crf", "18", "-row-mt", "1", "-deadline", "good",
                       "-cpu-used", "4", "-auto-alt-ref", "0", a.out], stdin=subprocess.PIPE)
prev = None; n = 0
for f in frames(a.clip, W, meta=meta):
    t = n / fps
    m = person_mask(seg, f).astype(np.float32)
    # componentes: fuera manchas chicas; en tramos "solo-izq", solo la persona cuyo centro está a la izquierda
    lab_n, lab, stats, cents = cv2.connectedComponentsWithStats((m > 0.5).astype(np.uint8))
    keep = np.zeros_like(m)
    solo = any(x0 <= t < x1 for x0, x1 in tramos)
    for k in range(1, lab_n):
        if stats[k, cv2.CC_STAT_AREA] < 0.004 * W * H: continue
        if solo and cents[k][0] > 0.55 * W: continue
        keep[lab == k] = 1
    m = m * cv2.dilate(keep, np.ones((15, 15), np.uint8))
    # suavizado temporal antes del guiado (sin parpadeo), luego borde pegado a la imagen
    prev = m if prev is None else a.suavizado * m + (1 - a.suavizado) * prev
    gray = cv2.cvtColor(f, cv2.COLOR_RGB2GRAY).astype(np.float32) / 255
    g = guided(gray, prev, a.radio, a.eps)
    g = np.clip((g - 0.5) * 3 + 0.5, 0, 1)
    g = cv2.GaussianBlur(g, (0, 0), 1.0)
    pr.stdin.write(np.dstack([f, (g * 255).astype(np.uint8)]).tobytes()); n += 1
pr.stdin.close(); pr.wait()
print(n, "cuadros")
