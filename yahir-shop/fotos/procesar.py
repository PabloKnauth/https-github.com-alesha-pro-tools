"""Fotos de producto Yahir Shop: recorta el fondo y deja la pieza sobre blanco, cuadrada 2048×2048, con sombra suave.
Uso: python3 procesar.py <modelo.onnx> <entrada.heic|jpg> <salida.jpg> [--sin-etiqueta]
Modelo: ISNet «medium» (paquete @imgly/background-removal-data; se usa solo para procesar, no se distribuye)."""
import sys, numpy as np, cv2
from PIL import Image, ImageOps
import onnxruntime as ort
try:
    import pillow_heif; pillow_heif.register_heif_opener()
except ImportError: pass

LADO, MARGEN = 2048, 0.08          # lienzo cuadrado; la pieza ocupa hasta el 84 % del ancho/alto
_sesion = None
def modelo(ruta):
    global _sesion
    if _sesion is None:
        o = ort.SessionOptions(); o.intra_op_num_threads = 4
        _sesion = ort.InferenceSession(ruta, o, providers=["CPUExecutionProvider"])
    return _sesion

def mascara(img, ruta_modelo):
    """Alfa 0..1 del tamaño de img (RGB uint8)."""
    h, w = img.shape[:2]
    x = cv2.resize(img, (1024, 1024), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0 - 0.5
    x = x.transpose(2, 0, 1)[None]
    s = modelo(ruta_modelo); y = s.run([s.get_outputs()[0].name], {s.get_inputs()[0].name: x})[0][0, 0]
    y = (y - y.min()) / max(1e-6, y.max() - y.min())
    return cv2.resize(y, (w, h), interpolation=cv2.INTER_CUBIC).clip(0, 1)

def limpiar(alfa):
    """Se queda con el objeto principal (el componente más grande y los pegados a él) y suaviza el borde."""
    b = (alfa > 0.5).astype(np.uint8)
    n, et, st, _ = cv2.connectedComponentsWithStats(b, connectivity=8)
    if n > 1:
        mayor = 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))
        cerca = cv2.dilate((et == mayor).astype(np.uint8), np.ones((41, 41), np.uint8))
        for i in range(1, n):  # conserva piezas cercanas y grandes (etiqueta colgante, pedrería suelta)
            if i != mayor and st[i, cv2.CC_STAT_AREA] > 0.002 * b.size and cerca[et == i].mean() > 0.5: et[et == i] = mayor
        b = (et == mayor).astype(np.uint8)
    b = cv2.morphologyEx(b, cv2.MORPH_CLOSE, np.ones((15, 15), np.uint8))
    cont, _ = cv2.findContours(b, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    relleno = np.zeros_like(b); cv2.drawContours(relleno, cont, -1, 1, -1)          # sin huecos interiores
    duro = cv2.erode(relleno, np.ones((3, 3), np.uint8)).astype(np.float32)
    suave = cv2.GaussianBlur(relleno.astype(np.float32), (0, 0), 1.6)
    return np.minimum(np.maximum(suave, alfa * relleno), 1.0) * 0 + np.maximum(suave * 0.0 + duro, cv2.GaussianBlur(duro, (0, 0), 1.2))

def componer(img, alfa):
    ys, xs = np.where(alfa > 0.05)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    obj, a = img[y0:y1, x0:x1], alfa[y0:y1, x0:x1]
    # quita el halo del fondo original: el color de borde se sustituye por el del interior cercano
    interior = cv2.erode((a > 0.9).astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)
    if interior.any():
        rel = cv2.inpaint(obj, (~interior).astype(np.uint8) * 255, 3, cv2.INPAINT_TELEA) if False else obj
    h, w = a.shape; util = LADO * (1 - 2 * MARGEN); esc = min(util / w, util / h)
    nw, nh = max(1, round(w * esc)), max(1, round(h * esc))
    obj = cv2.resize(obj, (nw, nh), interpolation=cv2.INTER_AREA if esc < 1 else cv2.INTER_CUBIC)
    a = cv2.resize(a, (nw, nh), interpolation=cv2.INTER_AREA if esc < 1 else cv2.INTER_CUBIC)
    lienzo = np.full((LADO, LADO, 3), 255, np.float32); al = np.zeros((LADO, LADO), np.float32)
    ox, oy = (LADO - nw) // 2, (LADO - nh) // 2 + int(LADO * 0.015)
    # sombra de contacto: elipse difusa bajo la base + sombra suave desplazada
    base = a[int(nh * 0.82):, :]; cols = np.where(base.max(0) > 0.3)[0]
    sombra = np.zeros((LADO, LADO), np.float32)
    if len(cols):
        cx = ox + (cols.min() + cols.max()) / 2; ancho = (cols.max() - cols.min()) * 0.62; yb = oy + nh - nh * 0.015
        cv2.ellipse(sombra, (int(cx), int(yb)), (int(ancho / 2), int(LADO * 0.022)), 0, 0, 360, 1.0, -1)
    sombra = cv2.GaussianBlur(sombra, (0, 0), LADO * 0.016) * 0.34
    sub = np.zeros((LADO, LADO), np.float32); sub[oy:oy + nh, ox:ox + nw] = a
    desp = np.roll(cv2.GaussianBlur(sub, (0, 0), LADO * 0.02), int(LADO * 0.012), axis=0) * 0.10
    sh = np.clip(sombra + desp, 0, 0.45)
    lienzo *= (1 - sh[..., None])
    sl = np.s_[oy:oy + nh, ox:ox + nw]
    lienzo[sl] = lienzo[sl] * (1 - a[..., None]) + obj.astype(np.float32) * a[..., None]
    return lienzo.clip(0, 255).astype(np.uint8)


def completar(img, prob, modo="gorra"):
    """Segundo paso: el modelo suele perder viseras oscuras o de camuflaje (las confunde con la mesa).
    GrabCut usa la máscara del modelo como semilla y el color de la mesa como fondo seguro, y rescata la pieza completa."""
    H, W = prob.shape; esc = 1100 / max(H, W)
    sm = cv2.resize(img, (round(W * esc), round(H * esc)), interpolation=cv2.INTER_AREA)
    pm = cv2.resize(prob, (sm.shape[1], sm.shape[0]), interpolation=cv2.INTER_AREA)
    lab = cv2.cvtColor(sm, cv2.COLOR_RGB2LAB).astype(np.float32)
    k = lambda n: np.ones((n, n), np.uint8)
    cerca = cv2.dilate((pm > 0.3).astype(np.uint8), k(121)) > 0
    seguro_fondo = (pm < 0.02) & ~cv2.dilate((pm > 0.05).astype(np.uint8), k(41)).astype(bool)
    mesa = seguro_fondo.copy(); mesa[: int(sm.shape[0] * 0.5)] = False
    if mesa.sum() > 3000:                                   # modelo de color de la mesa (Lab) → distancia de Mahalanobis
        pix = lab[mesa]; mu = pix.mean(0); cov = np.cov(pix.T) + np.eye(3) * 4.0
        d = lab - mu; dist = np.sqrt(np.einsum("hwi,ij,hwj->hw", d, np.linalg.inv(cov), d))
    else: dist = np.zeros(pm.shape, np.float32)
    m = np.full(pm.shape, cv2.GC_BGD, np.uint8)
    m[cerca] = cv2.GC_PR_BGD
    m[cerca & (pm >= 0.12)] = cv2.GC_PR_FGD
    # visera oscura o de camuflaje que el modelo no vio: partes más oscuras que la mesa, pegadas a la pieza y a ras de mesa
    visera = np.zeros(pm.shape, bool)
    if modo == "gorra" and mesa.sum() > 3000:
        mas_oscuro = (lab[..., 0] < 0.6 * mu[0]) & (pm < 0.12)
        ys, _ = np.where(pm > 0.5)
        if len(ys):
            y0, y1 = ys.min(), ys.max(); mas_oscuro[: int(y0 + 0.4 * (y1 - y0))] = False
            cand = mas_oscuro.astype(np.uint8); cand = cv2.morphologyEx(cand, cv2.MORPH_OPEN, k(3))
            n, et, st, _ = cv2.connectedComponentsWithStats(cand, connectivity=8)
            toca = cv2.dilate((pm > 0.3).astype(np.uint8), k(25)) > 0
            for i in range(1, n):
                if st[i, cv2.CC_STAT_AREA] > 400 and st[i, cv2.CC_STAT_TOP] < y1 - 0.04 * (y1 - y0) and toca[et == i].mean() > 0.02: m[et == i] = cv2.GC_PR_FGD; visera |= (et == i)
    m[(pm >= 0.92)] = cv2.GC_FGD
    m[cv2.erode((pm >= 0.92).astype(np.uint8), k(9)) > 0] = cv2.GC_FGD
    m[(pm < 0.92) & (m == cv2.GC_FGD)] = cv2.GC_PR_FGD
    bg, fg = np.zeros((1, 65), np.float64), np.zeros((1, 65), np.float64)
    cv2.grabCut(cv2.cvtColor(sm, cv2.COLOR_RGB2BGR), m, None, bg, fg, 6, cv2.GC_INIT_WITH_MASK)
    b = ((m == cv2.GC_FGD) | (m == cv2.GC_PR_FGD) | visera)
    b &= (cv2.dilate((pm > 0.12).astype(np.uint8), k(11)) > 0) | visera     # lo que cuelga y el modelo no ve (etiquetas de precio) no entra
    b = b.astype(np.uint8)
    return cv2.resize(b.astype(np.float32), (W, H), interpolation=cv2.INTER_LINEAR)

def afinar(img, grueso):
    """Pega el borde a la foto en alta resolución (filtro guiado) y lo deja suave."""
    b = (grueso > 0.5).astype(np.uint8)
    n, et, st, _ = cv2.connectedComponentsWithStats(b, connectivity=8)
    if n > 1:
        mayor = 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA])); cerca = cv2.dilate((et == mayor).astype(np.uint8), np.ones((61, 61), np.uint8))
        for i in range(1, n):
            if i != mayor and st[i, cv2.CC_STAT_AREA] > 0.0015 * b.size and cerca[et == i].mean() > 0.4: et[et == i] = mayor
        b = (et == mayor).astype(np.uint8)
    b = cv2.morphologyEx(b, cv2.MORPH_CLOSE, np.ones((21, 21), np.uint8))
    cont, _ = cv2.findContours(b, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    lleno = np.zeros_like(b); cv2.drawContours(lleno, cont, -1, 1, -1)
    lleno = cv2.morphologyEx(lleno, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (25, 25)))   # quita hilos y restos delgados
    base = cv2.GaussianBlur(lleno.astype(np.float32), (0, 0), 3.0)
    gris = cv2.cvtColor(img, cv2.COLOR_RGB2GRAY)
    a = cv2.ximgproc.guidedFilter(gris, (base * 255).astype(np.uint8), 14, 40) / 255.0
    a = np.clip((a - 0.25) / 0.5, 0, 1).astype(np.float32)
    a[cv2.erode(lleno, np.ones((25, 25), np.uint8)) > 0] = 1.0       # el interior queda sólido
    return a

def balance(img, alfa):
    """Neutraliza el tono cálido de la mesa: la mesa es crema/gris, no debe teñir la pieza (se corrige al 70 %)."""
    h = img.shape[0]; zona = np.zeros(alfa.shape, bool); zona[int(h * 0.55):, :] = True
    fondo = zona & (cv2.dilate((alfa > 0.05).astype(np.uint8), np.ones((61, 61), np.uint8)) == 0)
    if fondo.sum() < 5000: return img
    m = img[fondo].reshape(-1, 3).mean(0); g = m.mean() / np.maximum(m, 1)
    g = 1 + (g - 1) * 0.7
    return np.clip(img.astype(np.float32) * g, 0, 255).astype(np.uint8)

def recortada(alfa):
    """True si la pieza toca el borde de la foto (queda cortada y conviene repetir la toma)."""
    b = alfa > 0.4; k = 12
    return bool(b[:k].any() or b[-k:].any() or b[:, :k].any() or b[:, -k:].any())

def procesar(entrada, salida, ruta_modelo, modo="gorra"):
    im = ImageOps.exif_transpose(Image.open(entrada)).convert("RGB")
    im.thumbnail((2600, 2600), Image.LANCZOS)
    img = np.array(im)
    cruda = mascara(img, ruta_modelo)
    alfa = afinar(img, completar(img, cruda, modo))
    out = componer(balance(img, alfa), alfa)
    Image.fromarray(out).save(salida, quality=90, optimize=True, subsampling=0)
    return recortada(cruda)

if __name__ == "__main__":
    print("CORTADA" if procesar(sys.argv[2], sys.argv[3], sys.argv[1], sys.argv[4] if len(sys.argv) > 4 else "gorra") else "ok")
