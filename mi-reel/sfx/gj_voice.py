"""Limpieza de voz para los anuncios de Grupo Joyero.
 1) reduce ruido (perfil medido en las pausas); 2) comprime las pausas reales (silencio medido por energía, no por Whisper):
 pausas <0,5 s -> 0,12 s, pausas largas -> 0,26 s, y se van también las respiraciones; 3) quita muletillas, repeticiones y fragmentos
 de palabra; 4) parcha palabras cortadas/atoradas con la misma palabra de otra toma limpia de la misma voz ("replace");
 5) EQ + compresión suave. Uso: python3 gj_voice.py <dir> <a1..a5> [ops.json] -> <a>.clean.wav (48 kHz mono)
ops: {"replace":[{"t0":..,"t1":..,"parts":[["a1",s0,s1],..],"text":".."}], "drop":[[t0,t1],..]}  (tiempos del audio fuente)"""
import os, sys, json, subprocess, unicodedata, numpy as np
from scipy.io import wavfile
import noisereduce as nr
D, A = sys.argv[1:3]; OPS = json.load(open(sys.argv[3])) if len(sys.argv) > 3 else {}
SR = 48000; STEP = 0.005
def load(n):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", f"{D}/{n}.m4a", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True)
    return np.frombuffer(r.stdout, np.float32).copy()
def env_db(x):
    n = int(SR * STEP); m = len(x) // n; return 20 * np.log10(np.sqrt((x[:m * n].reshape(m, n) ** 2).mean(1)) + 1e-9)
def denoise(x, W):
    gaps = [(W[i][1] + 0.06, W[i + 1][0] - 0.06) for i in range(len(W) - 1) if W[i + 1][0] - W[i][1] > 0.3]
    nz = np.concatenate([x[int(a * SR):int(b * SR)] for a, b in gaps if b > a] or [x[:int(0.3 * SR)]])
    amt = float(os.environ.get('GJ_NR', '0.85'))
    if amt <= 0: return x
    return nr.reduce_noise(y=x, sr=SR, y_noise=nz, stationary=True, prop_decrease=amt, n_std_thresh_stationary=1.6, freq_mask_smooth_hz=250, time_mask_smooth_ms=40)
names = {A} | {p[0] for r in OPS.get("replace", []) for p in r["parts"]}
words = {n: json.load(open(f"{D}/{n}.words.json")) for n in names}
src = {n: denoise(load(n), words[n]) for n in names}; print("ruido reducido", sorted(names))
x = src[A]; W = words[A]
# ---- 1) compactar silencios reales -> segmentos [(a,b)] de la fuente que se conservan
db = env_db(x); noise_db = np.percentile(db, 10); THR = min(max(noise_db + 8, -48.0), -30.0)
sil = db < THR; segs = []; i = 0; n = len(db); keep_from = 0
while i < n:
    if sil[i]:
        j = i
        while j < n and sil[j]: j += 1
        L = (j - i) * STEP
        if L >= 0.16 and i > 0 and j < n:
            tgt = 0.26 if L >= 0.5 else 0.12
            if L > tgt + 0.02:
                segs.append((keep_from, i * STEP + tgt / 2)); keep_from = j * STEP - tgt / 2
        i = j
    else: i += 1
segs.append((keep_from, len(x) / SR))
def fwd(t):     # tiempo fuente -> tiempo tras compactar
    o = 0.0
    for a, b in segs:
        if t < a: return o
        if t <= b: return o + (t - a)
        o += b - a
    return o
y1 = np.concatenate([x[int(a * SR):int(b * SR)] for a, b in segs]); print(f"pausas: {len(x) / SR:.1f}s -> {len(y1) / SR:.1f}s (umbral {THR:.0f} dB, ruido {noise_db:.0f} dB)")
env1 = env_db(y1)
def snap(t, lo, hi):
    a, b = int(max(0, t + lo) / STEP), int(min(len(y1) / SR, t + hi) / STEP)
    return (a + int(np.argmin(env1[a:max(a + 1, b)]))) * STEP if b > a else t
# ---- 2) tropiezos automáticos + ops manuales, en tiempo compactado
def norm(w): return "".join(c for c in unicodedata.normalize("NFD", w.lower()) if unicodedata.category(c) != "Mn").strip(".,?¿!;:")
FILL = {"eh", "em", "mm", "este", "ehh", "eeh", "uh", "um", "ah", "mmm"}
edits = []   # (a, b, insert|None) en tiempo compactado
dropped = []
for i, w in enumerate(W):
    nx = W[i + 1] if i + 1 < len(W) else None; p = w[3] if len(w) > 3 else 1.0; kw = norm(w[2]); bad = False
    if kw in FILL: bad = True
    elif nx and kw == norm(nx[2]) and len(kw) > 1: bad = True
    elif nx and len(kw) >= 2 and norm(nx[2]).startswith(kw) and kw != norm(nx[2]) and p < 0.75: bad = True
    if bad: dropped.append((w[0], w[1]))
for a, b in OPS.get("drop", []): dropped.append((a, b))
for a, b in dropped: edits.append((snap(fwd(a), -0.06, 0.0), snap(fwd(b), 0.0, 0.06), None))
def gain_to(seg, ref): return seg * float(np.clip((np.sqrt((ref ** 2).mean()) + 1e-9) / (np.sqrt((seg ** 2).mean()) + 1e-9), 0.5, 2.0))
for r in OPS.get("replace", []):
    parts = []
    for nme, s0, s1 in r["parts"]:
        xs = src[nme]; es = env_db(xs)
        def sn(tt, lo, hi):
            a_, b_ = int(max(0, tt + lo) / STEP), int(min(len(xs) / SR, tt + hi) / STEP); return (a_ + int(np.argmin(es[a_:max(a_ + 1, b_)]))) * STEP
        parts.append(xs[int(sn(s0, -0.06, 0.0) * SR):int(sn(s1, 0.0, 0.06) * SR)])
    ref = x[int(r["t0"] * SR):int(r["t1"] * SR)]
    ins = np.concatenate([gain_to(p, ref) if len(ref) > 100 else p for p in parts])
    edits.append((snap(fwd(r["t0"]), -0.06, 0.0), snap(fwd(r["t1"]), 0.0, 0.06), ins))
edits.sort(key=lambda e: e[0])
out, cur = [], 0.0
def addf(seg, f=int(0.007 * SR)):
    seg = seg.copy()
    if out and len(seg) > 2 * f and len(out[-1]) > 2 * f: out[-1][-f:] *= np.linspace(1, 0, f); seg[:f] *= np.linspace(0, 1, f)
    out.append(seg)
for a, b, ins in edits:
    if a < cur: continue
    addf(y1[int(cur * SR):int(a * SR)])
    if ins is not None: addf(ins)
    cur = b
addf(y1[int(cur * SR):])
y = np.concatenate(out)
# recorta el silencio de inicio y final (quedan GJ_LEAD s antes de la primera palabra y 0,25 s al final; el video 2 conserva 1,3 s para su intro)
LEAD = float(os.environ.get("GJ_LEAD", "0.12")); ey = env_db(y); act = np.where(ey > THR)[0]
t_first = max(0.0, fwd(W[0][0]) - 0.30)      # inicio por Whisper (robusto con ruido); el final, por energía
lastA = (act[-1] * STEP + 0.30) if len(act) else len(y) / SR
y = y[int(t_first * SR):int(min(len(y) / SR, lastA) * SR)]
y = np.concatenate([np.zeros(int(LEAD * SR), np.float32), y, np.zeros(int(0.25 * SR), np.float32)])
wavfile.write(f"{D}/{A}{os.environ.get('GJ_SUF', '')}.edit.wav", SR, y.astype(np.float32))
chain = "highpass=f=80,equalizer=f=250:t=q:w=1.0:g=-2,equalizer=f=3200:t=q:w=1.0:g=2,highshelf=f=9000:g=1.5,acompressor=threshold=-24dB:ratio=2.5:attack=8:release=120:makeup=2dB,alimiter=limit=0.9"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f"{D}/{A}{os.environ.get('GJ_SUF', '')}.edit.wav", "-af", chain, "-ar", str(SR), "-ac", "1", "-c:a", "pcm_s24le", f"{D}/{A}{os.environ.get('GJ_SUF', '')}.clean.wav"], check=True)
print(f"{A}: {W[-1][1] - W[0][0]:.1f}s de voz -> {len(y) / SR:.1f}s | quitadas {len(dropped)} | parches {len(OPS.get('replace', []))}")
