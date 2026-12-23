"""Props de PKViral + mezcla de audio (voz Kokoro + efectos SOLO de sfx/myinstants) desde montaje.json.
  python3 -I pk_viral_props.py montaje.json voz.json voz.wav poses_dir salida_dir
Copia las poses a public/<dir>/, escribe salida_dir/props.json y salida_dir/mezcla.wav (−14 LUFS).
En montaje.json los tiempos enteros son índices de palabra (inicio de esa palabra) y los decimales son segundos."""
import json, os, shutil, subprocess, sys
import numpy as np
from scipy.io import wavfile
from scipy.signal import resample_poly

mont, vozj, vozw, poses, out = sys.argv[1:6]
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # mi-reel
M = json.load(open(mont, encoding="utf-8")); V = json.load(open(vozj, encoding="utf-8"))
W = V["words"]; DUR = V["duration"] + M.get("final", 1.0)
def T(x): return W[x]["s"] if isinstance(x, int) else float(x)

pub = os.path.join(R, "public", M["dir"]); os.makedirs(pub, exist_ok=True); os.makedirs(out, exist_ok=True)
usadas = {s[0] for s in M["shots"]} | {M["cta"]["img"]}
for n in usadas: shutil.copy(os.path.join(poses, n + ".png"), os.path.join(pub, n + ".png"))

shots = []
for i, (img, ini, o) in enumerate(M["shots"]):
    fin = T(M["shots"][i + 1][1]) if i + 1 < len(M["shots"]) else DUR
    shots.append({"img": f"{M['dir']}/{img}.png", "s": round(T(ini), 3), "e": round(fin, 3), **o})
huds = [{"s": round(T(a), 3), "e": round(T(b), 3), "text": t, "sub": sub, "x": x, "y": y} for a, b, t, sub, x, y in M["huds"]]
bubbles = [{"s": a, "e": b, "text": t, "x": x, "y": y, "cola": c} for a, b, t, x, y, c in M["bubbles"]]
taps = [{"s": s, "x": x, "y": y} for s, x, y in M.get("taps", [])]
c = M["cta"]; cta = {"s": round(T(c["word"]), 3), "img": f"{M['dir']}/{c['img']}.png", "titulo": c["titulo"], "sub": c["sub"], "boton": c["boton"]}
props = {"duration": round(DUR, 3), "words": [{"w": w["w"], "s": w["s"], "e": w["e"]} for w in W], "shots": shots,
         "huds": huds, "bubbles": bubbles, "taps": taps, "cta": cta}
json.dump(props, open(os.path.join(out, "props.json"), "w"), ensure_ascii=False, indent=1)

# ---- mezcla ----
SR = 48000
def leer(p):
    sr, x = wavfile.read(p); x = x.astype(np.float32)
    if x.dtype != np.float32 or np.abs(x).max() > 1.5: x = x / 32768.0
    if x.ndim > 1: x = x.mean(axis=1)
    if sr != SR: x = resample_poly(x, SR, sr).astype(np.float32)
    return x
mix = np.zeros(int(DUR * SR) + SR, np.float32)
v = leer(vozw); mix[:len(v)] += v
eventos = []
for cuando, nombre, db in M["sfx"]:
    if cuando == "cortes": eventos += [(s["s"], nombre, db) for s in shots[1:]]
    elif cuando == "huds": eventos += [(h["s"], nombre, db) for h in huds]
    else: eventos.append((T(cuando), nombre, db))
for t0, nombre, db in eventos:
    x = leer(os.path.join(R, "sfx", "myinstants", nombre + ".wav")) * 10 ** (db / 20)
    i = int(t0 * SR); n = min(len(x), len(mix) - i)
    if n > 0: mix[i:i + n] += x[:n]
mix = mix[: int(DUR * SR)]; mix /= max(1e-6, np.abs(mix).max()) / 0.9
tmp = os.path.join(out, "mezcla_pre.wav"); wavfile.write(tmp, SR, (mix * 32767).astype(np.int16))
subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", tmp, "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", str(SR),
                os.path.join(out, "mezcla.wav")], check=True)
os.remove(tmp)
print("LISTO", len(shots), "planos,", len(huds), "etiquetas,", len(eventos), "efectos,", round(DUR, 2), "s")
