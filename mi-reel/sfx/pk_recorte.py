"""Recorta un producto de su foto de catálogo (fondo blanco/claro, como las de Mercado Libre) → PNG con transparencia.
  python3 -I pk_recorte.py foto.jpg salida.png [--tol 18] [--caja x0,y0,x1,y1]
Rellena desde los bordes los píxeles casi blancos conectados al borde (no borra blancos dentro del producto),
suaviza el borde, agrega margen y recorta al contenido. Gratis: solo numpy/scipy/Pillow.
Si la foto no tiene fondo claro, avisa (código 2) para usar otra foto de la ficha."""
import argparse, sys
import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage

ap = argparse.ArgumentParser()
ap.add_argument("foto"); ap.add_argument("salida")
ap.add_argument("--tol", type=float, default=18, help="distancia máxima al color de fondo (0-255)")
ap.add_argument("--huecos", type=float, default=0, help="también borra huecos interiores de fondo mayores a este %% de la imagen (pulseras, cadenas)")
ap.add_argument("--caja", default="", help="recorte previo x0,y0,x1,y1 en píxeles")
a = ap.parse_args()

im = Image.open(a.foto).convert("RGB")
if a.caja: im = im.crop(tuple(int(v) for v in a.caja.split(",")))
x = np.asarray(im).astype(np.float32)
borde = np.concatenate([x[0], x[-1], x[:, 0], x[:, -1]])
fondo = np.median(borde, axis=0)
if fondo.mean() < 200 or np.mean(np.linalg.norm(borde - fondo, axis=1) < a.tol) < 0.6:
    print("SIN_FONDO_CLARO", fondo.round().tolist()); sys.exit(2)
cerca = np.linalg.norm(x - fondo, axis=2) < a.tol
lab, _ = ndimage.label(cerca)
ids = np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]])); ids = ids[ids > 0]
bg = np.isin(lab, ids)
if a.huecos:  # huecos interiores grandes (dentro de una pulsera o cadena cerrada)
    tam = ndimage.sum(cerca, lab, range(1, lab.max() + 1)); bg |= np.isin(lab, 1 + np.where(tam >= a.huecos / 100 * cerca.size)[0])
obj = ndimage.binary_opening(~bg, iterations=2)
if not a.huecos: obj = ndimage.binary_fill_holes(obj)
lab2, n = ndimage.label(obj)  # quita motas sueltas: conserva piezas de al menos 2 % del mayor
if n > 1:
    tam = ndimage.sum(obj, lab2, range(1, n + 1)); obj = np.isin(lab2, 1 + np.where(tam >= 0.02 * tam.max())[0])
alfa = Image.fromarray((obj * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2))
rgba = im.copy(); rgba.putalpha(alfa)
ys, xs = np.where(obj)
m = int(0.03 * max(im.size))
rgba = rgba.crop((max(0, xs.min() - m), max(0, ys.min() - m), min(im.width, xs.max() + m), min(im.height, ys.max() + m)))
rgba.save(a.salida)
print("LISTO", a.salida, rgba.size)
