#!/usr/bin/env python3
"""Nitidez "cámara profesional" para tomas suaves de 720p (Vestidos Pinky).

    python3 -I pinky_hd.py clip.mp4 clip_hd.mp4 [--models DIR] [--weight 0.75] [--frames A B] [--png DIR]

1. Escala a 1080x1920 (lanczos) + realce suave de detalle en todo el cuadro.
2. Detecta la cara (YOLOface) en todos los cuadros y SUAVIZA los 5 puntos en el tiempo (sin temblor).
3. Restaura la cara con GFPGAN 1.4 (ONNX, de facefusion-assets en GitHub) y la mezcla al `weight`
   con máscara difuminada, así la piel conserva textura y no parece filtro.
Sin GPU: ~1 s por cuadro con 4 núcleos.
"""
import argparse, os, subprocess, sys, json
import numpy as np, cv2, onnxruntime as ort

ap = argparse.ArgumentParser()
ap.add_argument("src"); ap.add_argument("out")
ap.add_argument("--models", default=os.path.expanduser("~/.cache/replica/ff_models"))
ap.add_argument("--weight", type=float, default=0.75)
ap.add_argument("--sharp", type=float, default=0.55)
ap.add_argument("--frames", type=int, nargs=2)
ap.add_argument("--png")
ap.add_argument("--skip", help="props.json: sin restauración de cara donde la tapa un B-roll/teléfono (la cara solo sale en círculo)")
a = ap.parse_args()

W, H = 1080, 1920
so = ort.SessionOptions(); so.intra_op_num_threads = os.cpu_count()
det = ort.InferenceSession(f"{a.models}/yoloface_8n.onnx", so, providers=["CPUExecutionProvider"])
gfp = ort.InferenceSession(f"{a.models}/gfpgan_1.4.onnx", so, providers=["CPUExecutionProvider"])
TPL = np.array([[0.37691676, 0.46864664], [0.62285697, 0.46912813], [0.50123859, 0.61331904],
                [0.39308822, 0.72541100], [0.61150205, 0.72490465]], np.float32) * 512

def probe(f):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-count_packets", "-show_entries",
                        "stream=width,height,nb_read_packets,r_frame_rate", "-of", "json", f], capture_output=True, text=True)
    s = json.loads(r.stdout)["streams"][0]; n, d = s["r_frame_rate"].split("/")
    return s["width"], s["height"], int(s["nb_read_packets"]), float(n) / float(d)

sw, sh, N, fps = probe(a.src)
f0, f1 = (a.frames if a.frames else (0, N))

def frames():
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", a.src, "-vf", f"select='between(n\\,{f0}\\,{f1 - 1})'",
                          "-vsync", "0", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE)
    sz = sw * sh * 3
    while True:
        b = p.stdout.read(sz)
        if len(b) < sz: break
        yield np.frombuffer(b, np.uint8).reshape(sh, sw, 3)
    p.wait()

def detect(fr):
    r = min(640 / fr.shape[0], 640 / fr.shape[1])
    im = cv2.resize(fr, (int(fr.shape[1] * r), int(fr.shape[0] * r)))
    pad = np.zeros((640, 640, 3), np.float32); pad[:im.shape[0], :im.shape[1]] = im
    x = ((pad - 127.5) / 128.0).transpose(2, 0, 1)[None]
    o = det.run(None, {"input": x})[0][0].T
    i = int(np.argmax(o[:, 4]))
    if o[i, 4] < 0.5: return None
    return (o[i, 5:].reshape(5, 3)[:, :2] / r).astype(np.float32)

# Pase 1: puntos de la cara en todos los cuadros (sobre el cuadro escalado a 1080)
sc = W / sw
pts = []
for fr in frames():
    k = detect(fr)
    pts.append(None if k is None else k * sc)
n = len(pts)
ok = np.array([p is not None for p in pts])
P = np.zeros((n, 5, 2), np.float32)
if ok.any():
    idx = np.where(ok)[0]
    for j in range(5):
        for c in range(2):
            P[:, j, c] = np.interp(np.arange(n), idx, np.array([pts[i][j, c] for i in idx]))
    # suavizado temporal, sin cruzar saltos de corte (movimiento > 40 px entre cuadros)
    jump = np.r_[0, (np.abs(np.diff(P[:, 2, :], axis=0)).max(1) > 40).cumsum()]
    Ps = P.copy()
    for seg in np.unique(jump):
        m = jump == seg
        for j in range(5):
            for c in range(2):
                Ps[m, j, c] = cv2.GaussianBlur(P[m, j, c].reshape(-1, 1), (1, 0), 1.6).ravel() if m.sum() > 2 else P[m, j, c]
    P = Ps

blur = int(512 * 0.5 * 0.3); mask = np.ones((512, 512), np.float32)
b2 = max(blur // 2, 1); mask[:b2] = 0; mask[-b2:] = 0; mask[:, :b2] = 0; mask[:, -b2:] = 0
mask = cv2.GaussianBlur(mask, (0, 0), blur * 0.25)

def restore(big, kp):
    M = cv2.estimateAffinePartial2D(kp, TPL, method=cv2.RANSAC, ransacReprojThreshold=100)[0]
    crop = cv2.warpAffine(big, M, (512, 512), borderMode=cv2.BORDER_REPLICATE, flags=cv2.INTER_AREA)
    x = ((crop[:, :, ::-1].astype(np.float32) / 255 - 0.5) / 0.5).transpose(2, 0, 1)[None]
    y = np.clip(gfp.run(None, {"input": x})[0][0], -1, 1)
    y = ((y + 1) / 2 * 255).transpose(1, 2, 0)[:, :, ::-1]
    y = crop.astype(np.float32) * (1 - a.weight) + y * a.weight
    Mi = cv2.invertAffineTransform(M)
    back = cv2.warpAffine(y, Mi, (W, H), borderMode=cv2.BORDER_REPLICATE, flags=cv2.INTER_LINEAR)
    m = cv2.warpAffine(mask, Mi, (W, H))[..., None]
    return big.astype(np.float32) * (1 - m) + back * m

SKIP = []
if a.skip:
    pr = json.load(open(a.skip))
    SKIP = [(b["at"] + 0.12, b["until"] - 0.12) for b in pr.get("broll", [])] + \
           [(o["at"] + 0.2, o["until"] - 0.12) for o in pr.get("overlays", []) if o.get("type") == "phone"]
covered = lambda tt: any(x <= tt < y for x, y in SKIP)
enc = None
if not a.png:
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(fps),
                            "-i", "-", "-i", a.src, "-map", "0:v", "-map", "1:a?", "-c:a", "copy", "-c:v", "libx264", "-crf", "14",
                            "-preset", "medium", "-g", "30", "-pix_fmt", "yuv420p", "-color_primaries", "bt709", "-color_trc", "bt709",
                            "-colorspace", "bt709", "-shortest", a.out], stdin=subprocess.PIPE)
else:
    os.makedirs(a.png, exist_ok=True)
for i, fr in enumerate(frames()):
    big = cv2.resize(fr, (W, H), interpolation=cv2.INTER_LANCZOS4).astype(np.float32)
    if a.sharp > 0:   # realce de detalle fino (no de bordes gruesos): evita halos
        big = big + a.sharp * (big - cv2.GaussianBlur(big, (0, 0), 1.4))
    big = np.clip(big, 0, 255)
    if ok.any() and not covered((f0 + i) / fps): big = restore(big, P[i])
    out = np.clip(big + 0.5, 0, 255).astype(np.uint8)
    if enc: enc.stdin.write(out.tobytes())
    else: cv2.imwrite(f"{a.png}/{f0 + i:05d}.png", out)
    if i % 150 == 0: print(f"{i}/{n}", flush=True)
if enc: enc.stdin.close(); sys.exit(enc.wait())
