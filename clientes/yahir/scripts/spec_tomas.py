"""Spec de cortar.py a partir de rangos de palabras por toma (videos de Yahir con muchas tomas cortas, dic 2026).
Uso: python3 spec_tomas.py plan.json spec_salida.json
plan: {"salida": ".../cortes/N.mov", "raw": "dir con YS_NN.mp4", "tr": "dir con YS_NN.json",
       "tramos": [["19", 0, 13], ["21", 2, 7], ...]}   # toma, primera y última palabra (índices de Whisper)
- Whisper alarga hacia atrás la palabra que sigue a una pausa (p. ej. "una" 4,40–5,76 cuando empieza en 5,6): el inicio
  real se toma de la envolvente de voz (300–3400 Hz, piso de la sala + 7 dB) y se guarda YS_NN.fix.json.
- Piezas: se corta en huecos >= 0,35 s entre palabras (fin + 0,12 / inicio − 0,08). Los FINES salen de Whisper + margen:
  cortar por envolvente se comió finales dichos bajito ("a 7 y media", "México").
- Cada pieza cambia de encuadre (z 1,0 / 1,36 / 1,18 / 1,3 sobre fuente 1440x2560, cara al ~30 % de alto, Haar)."""
import json, sys, subprocess
import numpy as np, cv2
P = json.load(open(sys.argv[1])); SR = 16000; WIN = 0.01
def env(clip):
    y = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", clip, "-ac", "1", "-ar", str(SR), "-af", "highpass=f=300,lowpass=f=3400",
                                      "-f", "f32le", "-"], capture_output=True, check=True).stdout, np.float32)
    n = int(SR * WIN); k = len(y) // n
    return 20 * np.log10(np.sqrt((y[:k * n].reshape(k, n) ** 2).mean(1) + 1e-12))
def cara(clip, dur):
    cas = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml"); C = []
    for f in (0.3, 0.5, 0.7):
        im = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{dur*f:.2f}", "-i", clip, "-frames:v", "1", "-vf", "scale=720:1280",
                             "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True).stdout
        if len(im) < 720 * 1280: continue
        g = np.frombuffer(im, np.uint8).reshape(1280, 720)
        fs = cas.detectMultiScale(g, 1.1, 6, minSize=(50, 50))
        if len(fs): x, y, w, h = max(fs, key=lambda r: r[2]); C.append(((x + w / 2) / 720, (y + h / 2) / 1280))
    return np.median(np.array(C), 0) if C else np.array([0.5, 0.25])
ZS = [1.0, 1.36, 1.18, 1.3]; fuentes = {}; tramos = []; info = {}; zi = 0
for k, wa, wb in P["tramos"]:
    clip = f"{P['raw']}/YS_{k}.mp4"
    if k not in info:
        W = json.load(open(f"{P['tr']}/YS_{k}.json")); db = env(clip); dur = len(db) * WIN
        sm = np.convolve(db, np.ones(5) / 5, mode="same"); on = sm > np.percentile(db, 10) + 7
        Wf = [list(w) for w in W]
        for w in Wf:
            if w[1] - w[0] > 0.5:
                j0, j1 = int(w[0] / WIN), int(max(w[0], w[1] - 0.15) / WIN)
                hit = np.where(on[j0:j1])[0]
                if len(hit): w[0] = round(max(w[0], (j0 + hit[0]) * WIN - 0.06), 3)
        fixp = f"{P['tr']}/YS_{k}.fix.json"; json.dump(Wf, open(fixp, "w"), ensure_ascii=False)
        fuentes[k] = {"clip": clip, "words": fixp}; info[k] = (Wf, dur, cara(clip, dur))
    Wf, dur, (fx, fy) = info[k]; ws = Wf[wa:wb + 1]
    cortes = [[ws[0][0] - 0.10, None]]
    for w1, w2 in zip(ws, ws[1:]):
        if w2[0] - w1[1] >= 0.35: cortes[-1][1] = w1[1] + 0.12; cortes.append([w2[0] - 0.08, None])
    cortes[-1][1] = ws[-1][1] + 0.30
    for t0, t1 in cortes:
        t0 = max(0.0, t0); t1 = min(dur, t1)
        if t1 - t0 < 0.15: continue
        z = ZS[zi % len(ZS)]; zi += 1
        cx = float(np.clip(fx, 0.5 / z, 1 - 0.5 / z)); cy = float(np.clip(fy + 0.2 / z, 0.5 / z, 1 - 0.5 / z))
        tramos.append([k, round(t0, 2), round(t1, 2), 1, {"z": z, "cx": round(cx, 3), "cy": round(cy, 3)}])
sp = {"salida": P["salida"], "fuentes": fuentes, "tramos": tramos, "acortar": False}
json.dump(sp, open(sys.argv[2], "w"), indent=1)
print(len(tramos), "piezas,", round(sum(t[2] - t[1] for t in tramos), 2), "s")
