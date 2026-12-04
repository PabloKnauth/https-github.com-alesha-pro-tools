"""Micro animación de monedas y billetes que salen del bolsillo en cada golpe (dibujados aquí, sin material ajeno).
Uso: python3 monedas.py entrada.mov eventos.json salida.mov
eventos.json: [{"t": 31.20, "x": 0.37, "y": 0.80, "monedas": 6, "billetes": 2, "semilla": 1}]  (t en s del clip, x/y 0-1)
Solo toca los cuadros de cada ráfaga (~0,75 s); el resto se copia tal cual (recompresión CRF 6) y el audio se copia.
"""
import json, subprocess, sys, math
import numpy as np, cv2

src, ef, out = sys.argv[1:4]
EV = json.load(open(ef))
pr = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,r_frame_rate",
                                "-of", "json", src], capture_output=True, text=True).stdout)["streams"][0]
W, H = pr["width"], pr["height"]; num, den = map(int, pr["r_frame_rate"].split("/")); FPS = num / den
DUR, G = 0.75, 4200.0
SS = 2  # sobremuestreo del parche para bordes limpios


def particulas(e):
    rng = np.random.default_rng(e.get("semilla", 1)); P = []
    for i in range(e.get("monedas", 6)):
        P.append(dict(k="m", d=rng.uniform(0, 0.08), vx=rng.uniform(-650, 650), vy=-rng.uniform(1350, 2050),
                      r=W * rng.uniform(0.026, 0.032), w=rng.uniform(9, 16) * rng.choice([-1, 1]), ph=rng.uniform(0, 6.3)))
    for i in range(e.get("billetes", 2)):
        P.append(dict(k="b", d=rng.uniform(0.02, 0.10), vx=rng.uniform(-420, 420), vy=-rng.uniform(1150, 1550),
                      r=W * 0.068, w=rng.uniform(3, 6) * rng.choice([-1, 1]), ph=rng.uniform(-0.5, 0.5)))
    return P


def signo(img, fs, color, center=None, sx=1.0, ang=0.0):
    """Dibuja "$" (OpenCV solo escribe texto en 8 bits): máscara uint8, angostada y girada, mezclada sobre img (float BGRA)."""
    h, w = img.shape[:2]; th_ = max(1, int(fs * 2.2)); cx, cy = center or (w // 2, h // 2)
    (tw, th), _ = cv2.getTextSize("$", cv2.FONT_HERSHEY_DUPLEX, fs, th_)
    m = np.zeros((h, w), np.uint8); cv2.putText(m, "$", (cx - tw // 2, cy + th // 2), cv2.FONT_HERSHEY_DUPLEX, fs, 255, th_, cv2.LINE_AA)
    if sx != 1.0: m = cv2.warpAffine(m, np.float32([[sx, 0, cx - sx * cx], [0, 1, 0]]), (w, h))
    if ang: m = cv2.warpAffine(m, cv2.getRotationMatrix2D((cx, cy), -ang, 1.0), (w, h))
    a = m.astype(np.float32)[..., None] / 255 * img[..., 3:4]
    img[..., :3] = img[..., :3] * (1 - a) + np.float32(color) * a


def ease_out(x): return 1 - (1 - min(max(x, 0), 1)) ** 3


def moneda(r, giro, a):
    """Moneda dorada vista girando: elipse con canto, cara con degradado, aro y brillo. Devuelve BGRA (parche)."""
    s = int(r * 2.6 * SS) | 1; c = s // 2; R = r * SS
    img = np.zeros((s, s, 4), np.float32)
    sx = max(0.12, abs(math.cos(giro)))
    ax = (int(R * sx), int(R)); ang = math.degrees(a)
    # canto (más oscuro), desplazado según el giro
    off = int(R * 0.10 * (1 - sx)) * (1 if math.cos(giro) > 0 else -1)
    cv2.ellipse(img, (c + off, c), ax, ang, 0, 360, (20, 95, 150, 1), -1, cv2.LINE_AA)
    # cara: degradado radial dorado
    face = np.zeros((s, s), np.float32); cv2.ellipse(face, (c, c), ax, ang, 0, 360, 1, -1, cv2.LINE_AA)
    yy, xx = np.mgrid[0:s, 0:s].astype(np.float32)
    g = np.clip(1 - ((xx - c + R * 0.35) ** 2 + (yy - c + R * 0.35) ** 2) ** 0.5 / (R * 2.0), 0, 1)
    col = np.stack([40 + 60 * g, 150 + 70 * g, 205 + 45 * g], -1)  # BGR oro
    img[..., :3] = img[..., :3] * (1 - face[..., None]) + col * face[..., None]
    img[..., 3] = np.maximum(img[..., 3], face)
    # aro interior y signo $ cuando se ve de frente
    cv2.ellipse(img, (c, c), (max(1, int(ax[0] * 0.78)), int(ax[1] * 0.78)), ang, 0, 360, (30, 120, 175, 1), max(1, int(SS * r * 0.07)), cv2.LINE_AA)
    if sx > 0.55:
        signo(img, R / 38.0, (25, 110, 165), (c, c), sx, ang)
    # brillo especular
    hl = np.zeros((s, s), np.float32)
    cv2.ellipse(hl, (int(c - ax[0] * 0.35), int(c - ax[1] * 0.4)), (max(1, int(ax[0] * 0.28)), max(1, int(ax[1] * 0.16))), ang - 30, 0, 360, 1, -1, cv2.LINE_AA)
    hl = cv2.GaussianBlur(hl, (0, 0), R * 0.08) * face * 0.75
    img[..., :3] = img[..., :3] * (1 - hl[..., None]) + 255 * hl[..., None]
    return cv2.resize(img, (s // SS, s // SS), interpolation=cv2.INTER_AREA)


def billete(r, giro, a):
    """Billete genérico verde (no imita ninguna moneda real): rectángulo con marco claro, óvalo central y $."""
    w, h = int(r * 2 * SS), int(r * 0.95 * SS); s = int(r * 2.6 * SS) | 1; c = s // 2
    b = np.zeros((h, w, 4), np.float32)
    b[..., :3] = (95, 160, 105); b[..., 3] = 1
    yy = np.linspace(0, 1, h)[:, None]; b[..., :3] *= (0.85 + 0.25 * (1 - yy))[..., None]
    m = max(2, int(h * 0.09)); cv2.rectangle(b, (m, m), (w - m, h - m), (170, 215, 175, 1), max(1, SS * 2), cv2.LINE_AA)
    cv2.ellipse(b, (w // 2, h // 2), (int(h * 0.36), int(h * 0.34)), 0, 0, 360, (150, 200, 158, 1), -1, cv2.LINE_AA)
    signo(b, h / 60.0, (60, 120, 70))
    for k in (0.16, 0.84):
        cv2.circle(b, (int(w * k), h // 2), int(h * 0.13), (150, 200, 158, 1), max(1, SS), cv2.LINE_AA)
    sy = max(0.15, abs(math.cos(giro)))  # se dobla/voltea en el aire
    b = cv2.resize(b, (w, max(2, int(h * sy))))
    img = np.zeros((s, s, 4), np.float32); y0 = c - b.shape[0] // 2; x0 = c - w // 2
    img[y0:y0 + b.shape[0], x0:x0 + w] = b
    M = cv2.getRotationMatrix2D((c, c), math.degrees(a), 1.0)
    img = cv2.warpAffine(img, M, (s, s), flags=cv2.INTER_LINEAR)
    return cv2.resize(img, (s // SS, s // SS), interpolation=cv2.INTER_AREA)


def pegar(fr, spr, cx, cy, alpha):
    h, w = spr.shape[:2]; x0, y0 = int(cx - w / 2), int(cy - h / 2)
    xa, ya, xb, yb = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
    if xa >= xb or ya >= yb: return
    s = spr[ya - y0:yb - y0, xa - x0:xb - x0]
    # sombra suave para que se lean sobre fondo blanco
    sh = cv2.GaussianBlur(s[..., 3], (0, 0), max(1.0, w * 0.04)) * 0.35 * alpha
    roi = fr[ya:yb, xa:xb]
    roi[:] = roi * (1 - sh[..., None])
    a = s[..., 3:4] * alpha
    roi[:] = roi * (1 - a) + s[..., :3] * a


PS = [(e, particulas(e)) for e in EV]
enc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", pr["r_frame_rate"],
                        "-i", "-", "-i", src, "-map", "0:v", "-map", "1:a?", "-c:v", "libx264", "-crf", "6", "-preset", "slow",
                        "-pix_fmt", "yuv420p", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
                        "-c:a", "copy", out], stdin=subprocess.PIPE)
dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", src, "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE)
i = 0; n = W * H * 3
while True:
    buf = dec.stdout.read(n)
    if len(buf) < n: break
    t = i / FPS; fr = None
    for e, P in PS:
        if not (e["t"] <= t < e["t"] + DUR + 0.1): continue
        if fr is None: fr = np.frombuffer(buf, np.uint8).reshape(H, W, 3).astype(np.float32)
        for p in sorted(P, key=lambda q: q["k"] == "m"):  # billetes detrás, monedas delante
            u = t - e["t"] - p["d"]
            if u < 0 or u > DUR: continue
            x = e["x"] * W + p["vx"] * u; y = e["y"] * H + p["vy"] * u + 0.5 * G * u * u
            if p["k"] == "b": y -= 0.5 * G * u * u * 0.55  # el aire frena los billetes
            sc = 0.45 + 0.55 * ease_out(u / 0.07)
            al = min(1.0, u / 0.03) * (1 - max(0.0, (u - (DUR - 0.18)) / 0.18))
            giro = p["ph"] + p["w"] * u
            spr = moneda(p["r"] * sc, giro, giro * 0.3) if p["k"] == "m" else billete(p["r"] * sc, giro, p["ph"] + 0.6 * p["w"] * u * 0.2)
            pegar(fr, spr, x, y, al)
    enc.stdin.write(buf if fr is None else np.clip(fr + 0.5, 0, 255).astype(np.uint8).tobytes())
    i += 1
enc.stdin.close(); enc.wait()
print(out, i, "cuadros", len(EV), "ráfagas")
