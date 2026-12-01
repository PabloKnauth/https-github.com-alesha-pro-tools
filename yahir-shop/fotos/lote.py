"""Procesa las fotos descargadas de Drive: las empareja con su nombre por tamaño de archivo, lee la hora de captura (EXIF),
las ordena por hora y las recorta. Uso: python3 lote.py <modelo.onnx> <carpeta_blobs> <manifiesto.jsonl> <salida> [gorra|prenda]"""
import sys, os, glob, json, datetime
from PIL import Image, ImageOps, ImageDraw
import pillow_heif; pillow_heif.register_heif_opener()
import procesar as P
modelo, blobs, manif, salida = sys.argv[1:5]; modo = sys.argv[5] if len(sys.argv) > 5 else "gorra"
os.makedirs(salida, exist_ok=True)
por_tam = {}
for l in open(manif):
    r = json.loads(l); por_tam.setdefault(r["size"], []).append(r["title"].split(".")[0])
hechos = {os.path.basename(f)[:-4] for f in glob.glob(os.path.dirname(os.path.abspath(salida)) + "/lote*/*.jpg")}
filas = []
for f in glob.glob(blobs + "/mcp-Google_Drive-blob-*.bin"):
    t = por_tam.get(os.path.getsize(f))
    if not t or len(t) != 1 or t[0] in hechos: continue
    try: ex = Image.open(f).getexif().get_ifd(0x8769).get(0x9003) or Image.open(f).getexif().get(306)
    except Exception: ex = None
    filas.append((ex or "", t[0], f))
filas.sort()
print(len(filas), "fotos nuevas")
res = []
for ex, n, f in filas:
    im = ImageOps.exif_transpose(Image.open(f)).convert("RGB"); tmp = f"/tmp/{n}.jpg"; im.save(tmp, quality=92)
    cortada = P.procesar(tmp, f"{salida}/{n}.jpg", modelo, modo)
    res.append((ex, n, cortada)); os.remove(tmp)
json.dump(res, open(salida + "/lote_%s.json" % datetime.datetime.now().strftime("%H%M%S"), "w"))
for ex, n, c in res: print(n, ex, "CORTADA" if c else "ok")
