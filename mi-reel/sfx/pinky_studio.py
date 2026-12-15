"""Vestidos Pinky v3: integra a la presentadora en el fondo de estudio con la luz del propio fondo.

Uso: python3 pinky_studio.py clip.mp4 matte.webm studio.jpg plate.mp4 person.webm [--frame N out.png]
- plate.mp4: fondo + persona ya integrada (720x1280, mismo fps y duración que el clip).
- person.webm: la misma persona integrada con alfa (para el texto detrás de ella).
Integración (todo calculado del propio fondo, sin parpadeo porque los mapas son fijos):
1. Mapa de iluminante: color del fondo muy desenfocado / color de la pared original -> la persona recibe la luz de la escena
   (ventana neutra a la izquierda, lámpara naranja a la derecha), mezclado al ~60 % en color y ~45 % en luz.
2. Negros como los del fondo (la toma del iPhone tiene negros grisáceos) y contraste algo más suave.
3. Envoltura de luz: el fondo desenfocado se mete unos px en el borde de la silueta; borde cálido del lado de la lámpara.
4. Oclusión: el fondo se oscurece un poco alrededor de la persona. 5. Grano común a todo el cuadro.
"""
import subprocess, sys, json
import numpy as np, cv2

clip, matte, studio, out_plate, out_person = sys.argv[1:6]
one = sys.argv[7:9] if len(sys.argv) > 7 and sys.argv[6] == "--frame" else None
W, H = 720, 1280
meta = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=r_frame_rate,nb_frames",
                                  "-of", "json", clip], capture_output=True, text=True).stdout)["streams"][0]
fps = meta["r_frame_rate"]

bg = cv2.resize(cv2.imread(studio)[:, :, ::-1], (W, H), interpolation=cv2.INTER_CUBIC).astype(np.float32) / 255
bg = cv2.GaussianBlur(bg, (0, 0), 1.6)                        # profundidad de campo (y oculta el reescalado)
WALL = np.array([0.824, 0.744, 0.638], np.float32)            # pared original (luz con la que se grabó)
illum = cv2.GaussianBlur(bg, (0, 0), 70) / WALL               # luz de la escena en cada punto
lum = lambda x: (0.2126 * x[..., 0] + 0.7152 * x[..., 1] + 0.0722 * x[..., 2])
L = lum(illum)[..., None]
chroma = illum / np.maximum(L, 1e-3)
# color al 60 %, luz al 45 % pero normalizada para que la cara (zona central alta) no quede oscura
face_L = float(np.median(L[380:760, 250:470]))
Ln = (L / face_L) ** 0.45 * 0.97
GAIN = (chroma ** 0.6) * Ln
GAIN /= np.maximum(lum(GAIN)[..., None] / Ln, 1e-3)           # que el tinte no cambie la luz
blur_bg = cv2.GaussianBlur(bg, (0, 0), 18)
xs = np.linspace(0, 1, W, dtype=np.float32)[None, :, None]
LAMP = np.array([1.0, 0.55, 0.22], np.float32)               # color de la lámpara (medido del fondo)
rim_side = np.clip((xs - 0.45) / 0.4, 0, 1)                   # borde cálido del lado derecho
grain_rng = np.random.default_rng(7)

def process(rgb, a):
    a = np.clip((a - 0.2) / 0.6, 0, 1)                         # zonas semitransparentes del matte (brazos, manos) -> sólidas
    a = cv2.erode(a, np.ones((3, 3), np.uint8), iterations=2)
    a = cv2.GaussianBlur(a, (0, 0), 1.3)
    inner = np.clip(a - cv2.GaussianBlur(cv2.erode(a, np.ones((3, 3), np.uint8), iterations=6), (0, 0), 4), 0, 1)[..., None]
    occl = cv2.GaussianBlur(a, (0, 0), 45)[..., None]
    # descontaminación del borde: los ~5 px exteriores toman el color del interior (quita el halo crema de la pared)
    ai = cv2.erode(a, np.ones((3, 3), np.uint8), iterations=5)
    k = cv2.GaussianBlur(ai, (0, 0), 7)[..., None]
    col = cv2.GaussianBlur(rgb * ai[..., None], (0, 0), 7) / np.maximum(k, 1e-4)
    w = cv2.GaussianBlur(ai, (0, 0), 1.5)[..., None]
    rgb = rgb * w + col * (1 - w)
    a = a[..., None]
    p = np.clip((rgb - 0.035) / 0.965, 0, 1)                    # negros como los del fondo
    p = 0.5 + (p - 0.5) * 0.94                                  # contraste un poco más suave
    p = np.clip(p * GAIN, 0, 1)
    p = p * (1 - 0.3 * inner) + blur_bg * 0.3 * inner         # envoltura de luz
    p = 1 - (1 - p) * (1 - LAMP * 0.35 * inner * rim_side)      # borde cálido (screen)
    b = bg * (1 - 0.22 * occl)
    out = p * a + b * (1 - a)
    g = grain_rng.normal(0, 0.011, (H, W, 1)).astype(np.float32)
    return np.clip(out + g, 0, 1), np.clip(p + g, 0, 1), a[..., 0]

def reader(cmd, n):
    pr = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    while True:
        buf = pr.stdout.read(n)
        if len(buf) < n: break
        yield buf

vid = reader(["ffmpeg", "-nostdin", "-v", "error", "-i", clip, "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-"], W * H * 3)
mat = reader(["ffmpeg", "-nostdin", "-v", "error", "-c:v", "libvpx-vp9", "-i", matte, "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}", "-"], W * H * 4)
if one:
    N = int(one[0])
    for k, (v, m) in enumerate(zip(vid, mat)):
        if k == N:
            rgb = np.frombuffer(v, np.uint8).reshape(H, W, 3).astype(np.float32) / 255
            a = np.frombuffer(m, np.uint8).reshape(H, W, 4)[..., 3].astype(np.float32) / 255
            out, _, _ = process(rgb, a)
            cv2.imwrite(one[1], (out[:, :, ::-1] * 255).astype(np.uint8)); break
    sys.exit()

enc1 = subprocess.Popen(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", fps, "-i", "-",
                         "-c:v", "libx264", "-crf", "15", "-g", "30", "-preset", "medium", "-pix_fmt", "yuv420p", "-color_primaries", "bt709",
                         "-color_trc", "bt709", "-colorspace", "bt709", out_plate], stdin=subprocess.PIPE)
enc2 = subprocess.Popen(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}", "-r", fps, "-i", "-",
                         "-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p", "-b:v", "0", "-crf", "22", "-row-mt", "1", "-deadline", "good",
                         "-cpu-used", "5", "-auto-alt-ref", "0", out_person], stdin=subprocess.PIPE)
n = 0
MAX = int(sys.argv[sys.argv.index("--max") + 1]) if "--max" in sys.argv else 10 ** 9
for v, m in zip(vid, mat):
    if n >= MAX: break
    rgb = np.frombuffer(v, np.uint8).reshape(H, W, 3).astype(np.float32) / 255
    a = np.frombuffer(m, np.uint8).reshape(H, W, 4)[..., 3].astype(np.float32) / 255
    out, pers, aa = process(rgb, a)
    enc1.stdin.write((out * 255 + 0.5).astype(np.uint8).tobytes())
    enc2.stdin.write(np.concatenate([(pers * 255 + 0.5).astype(np.uint8), (aa[..., None] * 255 + 0.5).astype(np.uint8)], 2).tobytes())
    n += 1
enc1.stdin.close(); enc2.stdin.close(); enc1.wait(); enc2.wait()
print(f"{n} cuadros integrados")
