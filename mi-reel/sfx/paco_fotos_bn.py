# Fotos reales (Pexels) -> blanco y negro editorial, recortadas 4:5; "recorte" = sujeto sin fondo (u2net_human_seg)
import sys, os, numpy as np
from PIL import Image, ImageOps, ImageFilter
src, dst = sys.argv[1], sys.argv[2]
spec = {  # nombre: (cx, cy) centro del recorte en fracción, o "rec"
    "collar1": (0.5, 0.7), "modelo": "rec", "collar2": (0.5, 0.5), "collar3": (0.5, 0.42), "manos1": (0.5, 0.55), "manos2": (0.5, 0.45),
    "anillo": (0.55, 0.5), "pulido": (0.5, 0.55), "caja": (0.45, 0.5), "aretes": (0.5, 0.35), "pulsera": (0.45, 0.5)}
def bn(im):
    g = ImageOps.grayscale(im); a = np.asarray(g).astype(np.float32) / 255
    a = np.clip((a - 0.04) / 0.92, 0, 1); a = a * a * (3 - 2 * a) * 0.85 + a * 0.15   # curva S suave
    rng = np.random.default_rng(7); a = np.clip(a + rng.normal(0, 0.018, a.shape), 0, 1)
    t = (a[..., None] * np.array([255, 250, 242])).astype(np.uint8)                   # papel apenas cálido
    return Image.fromarray(t)
os.makedirs(dst, exist_ok=True)
for n, c in spec.items():
    im = Image.open(os.path.join(src, ("manos2" if n == "modelo" else n) + ".jpg")).convert("RGB"); W, H = im.size
    if c == "rec":
        import onnxruntime as ort
        s = ort.InferenceSession(os.path.expanduser("~/.cache/replica/u2net_human_seg.onnx"))
        x = np.asarray(im.resize((320, 320))).astype(np.float32) / 255
        x = (x - [0.485, 0.456, 0.406]) / [0.229, 0.224, 0.225]
        m = s.run(None, {s.get_inputs()[0].name: x.transpose(2, 0, 1)[None].astype(np.float32)})[0][0, 0]
        m = (m - m.min()) / (m.max() - m.min() + 1e-6)
        al = Image.fromarray((m * 255).astype(np.uint8)).resize((W, H), Image.BILINEAR).filter(ImageFilter.GaussianBlur(1.2))
        out = bn(im).convert("RGBA"); out.putalpha(al)
        out = out.crop((0, int(H * 0.12), W, int(H * 0.72)))       # busto: cara, cuello y collar
        bb = out.split()[-1].point(lambda v: 255 if v > 40 else 0).getbbox(); out = out.crop(bb)
        out.save(os.path.join(dst, "F_" + n + ".png")); print(n, out.size); continue
    tw = min(W, int(H * 0.8)); th = int(tw / 0.8)
    cx, cy = c; x0 = int(min(max(cx * W - tw / 2, 0), W - tw)); y0 = int(min(max(cy * H - th / 2, 0), H - th))
    out = bn(im.crop((x0, y0, x0 + tw, y0 + th))).resize((800, 1000), Image.LANCZOS)
    out.save(os.path.join(dst, "F_" + n + ".jpg"), quality=90); print(n, out.size)
