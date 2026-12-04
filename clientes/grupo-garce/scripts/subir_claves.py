"""Sube cada página con palabra clave por encima de la cabeza para que la clave se lea completa (pedido del cliente).
Uso: python3 subir_claves.py props.json persona.webm [margen_px=12] [arriba_min=0.035]
Para cada página con clave: mide en el matte (alfa de la persona, con el mismo zoom de cámara) el punto más alto de la persona
durante la página, calcula la altura del bloque (renglones chicos + clave) y fija `y` para que el bloque termine encima de la
cabeza. Si no cabe entre el margen superior y la cabeza, reduce la clave (`ks`, mínimo 2,4×). Escribe props.json en su lugar.
"""
import json, subprocess, sys
import numpy as np

pp, matte = sys.argv[1], sys.argv[2]
MG = float(sys.argv[3]) if len(sys.argv) > 3 else 12
TOP = float(sys.argv[4]) if len(sys.argv) > 4 else 0.035
P = json.load(open(pp)); E = P["estilo"]["sub"]; W, H = 1080, 1920
FPS, w, h = 10, 135, 240
raw = subprocess.run(["ffmpeg", "-v", "error", "-c:v", "libvpx-vp9", "-i", matte, "-vf", f"fps={FPS},scale={w}:{h}",
                      "-f", "rawvideo", "-pix_fmt", "rgba", "-"], capture_output=True).stdout
A = np.frombuffer(raw, np.uint8).reshape(-1, h, w, 4)[..., 3]  # alfa (el decodificador vp9 conserva la transparencia)


def zoom(t):
    z = [q for q in P["zooms"] if q["t"] <= t + 1e-6]
    return z[-1] if z else {"s": 1, "x": 50, "y": 50}


def head_top(t0, t1):
    best = H
    for i in range(int(t0 * FPS), min(len(A), int(t1 * FPS) + 1)):
        rows = np.where((A[i] > 128).sum(1) >= 2)[0]
        if not len(rows): continue
        y = rows[0] / h * H; z = zoom(i / FPS); oy = z["y"] / 100 * H
        best = min(best, oy + (y - oy) * z["s"])
    return best


n = 0
for p in P["pages"]:
    keys = [x for ln in p["lines"] for x in ln if x.get("key")]
    if not keys: continue
    size = p.get("size", E["size"]); ht = head_top(p["t0"], p["t1"]); bottom = ht - MG
    ks = E["keyScale"]
    while True:
        T = Tb = K = 0; seen = False
        for ln in p["lines"]:
            kc = sum(len(x["text"]) + 1 for x in ln if x.get("key")) - 1
            if kc > 0:
                fz = min(size * ks, E.get("keyMaxW", E["maxW"]) * W / max(1, kc * E["keyFit"]))
                K += fz * E["lineH"]; seen = True; T += fz * E["lineH"]
            else:
                T += size * E["lineH"]
                if not seen: Tb += size * E["lineH"]
        # solo lo que va antes y la clave (detrás de la persona) deben quedar encima de la cabeza; lo de después va al frente
        if bottom - K * 0.92 - Tb >= TOP * H or ks <= 2.6: break
        ks = round(ks - 0.2, 2)
    top = max(TOP * H, bottom - K * 0.92 - Tb)
    p["y"] = round((top + T / 2) / H, 4)
    if ks != E["keyScale"]: p["ks"] = ks
    n += 1
    print(f"{p['t0']:6.2f} cabeza {ht/H:.3f}  y {p['y']:.3f}  ks {ks}  {' '.join(x['text'] for x in keys)}")
json.dump(P, open(pp, "w"))
print(n, "páginas con clave reubicadas")
