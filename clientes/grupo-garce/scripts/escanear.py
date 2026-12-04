"""Puntúa cada 0,2 s de una toma: nitidez, movimiento, temblor, mano en cuadro. Uso: escanear.py clip vf out.json"""
import sys, json, subprocess, numpy as np, cv2
src, vf, out = sys.argv[1], sys.argv[2], sys.argv[3]
w, h = 216, 384
p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", src, "-vf", (vf + "," if vf else "") + f"fps=10,scale={w}:{h}", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE)
F = []
while True:
    b = p.stdout.read(w * h * 3)
    if len(b) < w * h * 3: break
    F.append(np.frombuffer(b, np.uint8).reshape(h, w, 3))
R = []; prev = None
for i, f in enumerate(F):
    g = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)
    sharp = cv2.Laplacian(g, cv2.CV_64F).var()
    ycc = cv2.cvtColor(f, cv2.COLOR_BGR2YCrCb)
    skin = cv2.inRange(ycc, (40, 138, 80), (230, 175, 125))
    hand = float((skin[int(h * 0.45):] > 0).mean())
    mv = rot = 0.0
    if prev is not None:
        fl = cv2.calcOpticalFlowFarneback(prev, g, None, 0.5, 3, 15, 3, 5, 1.2, 0)
        mv = float(np.median(np.linalg.norm(fl, axis=2)))
        dx = fl[..., 0]; rot = float(np.std(dx.mean(1)))
    R.append([round(i / 10, 2), round(sharp, 1), round(mv, 2), round(rot, 2), round(hand, 3)]); prev = g
json.dump(R, open(out, "w"))
print(src, len(R))
