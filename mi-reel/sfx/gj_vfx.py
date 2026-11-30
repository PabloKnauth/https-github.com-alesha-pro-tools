"""Efectos de voz para los anuncios de Grupo Joyero (sobre la voz ya limpia).
 - ecos estéreo (ping-pong izq/der, filtrados) en las palabras clave que cierran frase (máx. 4, separados >= 2,5 s)
 - énfasis: +1,5 dB en las palabras destacadas
 - ambiente: reverb corta estéreo muy baja (-21 dB) para dar cuerpo
 - filtro de "llamada" (300-3400 Hz + saturación) en la palabra "celular"
Uso: python3 gj_vfx.py <voz.clean.wav> <props.json> <salida.wav>   (sale estéreo 48 kHz)"""
import sys, json, re, unicodedata, numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt, fftconvolve
src, props, out = sys.argv[1:4]
sr, v = wavfile.read(src); v = v.astype(np.float64)
if v.dtype.kind == "i" or np.abs(v).max() > 2: v = v / 2**31
if v.ndim > 1: v = v.mean(1)
P = json.load(open(props)); W = P["words"]
def nb(w): return "".join(c for c in unicodedata.normalize("NFD", w.lower()) if unicodedata.category(c) != "Mn").strip(".,?¿!;:")
hl = {nb(w) for w in P.get("highlight", [])}
L, R = v.copy(), v.copy()
def bp(x, lo, hi): return sosfilt(butter(2, [lo, hi], btype="band", fs=sr, output="sos"), x)
def seg(s, e): return int(max(0, s) * sr), int(min(len(v) / sr, e) * sr)
def fade(x, f=int(0.012 * sr)):
    x = x.copy(); f = min(f, len(x) // 2)
    if f > 0: x[:f] *= np.linspace(0, 1, f); x[-f:] *= np.linspace(1, 0, f)
    return x
# énfasis en palabras destacadas
for s, e, w in W:
    if nb(w) in hl:
        a, b = seg(s - 0.01, e + 0.02); g = np.ones(b - a) * (10 ** (1.5 / 20)); f = min(int(0.01 * sr), (b - a) // 2)
        if f > 0: g[:f] = np.linspace(1, g[f], f); g[-f:] = np.linspace(g[-f - 1], 1, f)
        L[a:b] *= g; R[a:b] *= g
# filtro de llamada en "celular"
for s, e, w in W:
    if nb(w) == "celular":
        a, b = seg(s - 0.02, e + 0.04); x = v[a:b]; ph = np.tanh(3 * bp(x, 300, 3400)) / 3; ph *= (np.sqrt((x ** 2).mean()) + 1e-9) / (np.sqrt((ph ** 2).mean()) + 1e-9)
        f = min(int(0.015 * sr), (b - a) // 2); m = np.ones(b - a); m[:f] = np.linspace(0, 1, f); m[-f:] = np.linspace(1, 0, f)
        L[a:b] = L[a:b] * (1 - m) + ph * m; R[a:b] = R[a:b] * (1 - m) + ph * m
# ecos en palabras clave que cierran frase (o antes de una pausa)
throws, last = [], -9
for i, (s, e, w) in enumerate(W):
    nxt = W[i + 1][0] if i + 1 < len(W) else e + 1
    if nb(w) in hl and (re.search(r"[.?!]$", w) or nxt - e > 0.25 or i == len(W) - 1) and s - last >= 2.5:
        throws.append((s, e, w)); last = s
throws = throws[-4:] if len(throws) > 4 else throws
L = np.concatenate([L, np.zeros(int(1.2 * sr))]); R = np.concatenate([R, np.zeros(int(1.2 * sr))])
D = 0.27
for s, e, w in throws:
    a, b = seg(s - 0.01, e + 0.05); x = fade(bp(v[a:b], 350, 5200))
    for k, g in enumerate([0.34, 0.2, 0.11], 1):
        o = a + int(k * D * sr); ch = L if k % 2 else R
        ch[o:o + len(x)] += x[:len(ch) - o] * g
# ambiente: reverb corta estéreo
rng = np.random.default_rng(3); n = int(0.55 * sr); t = np.arange(n) / sr; env = np.exp(-t * 6.9 / 0.55)
irL = sosfilt(butter(2, 6000, fs=sr, output="sos"), rng.standard_normal(n)) * env; irR = sosfilt(butter(2, 6000, fs=sr, output="sos"), rng.standard_normal(n)) * env
irL /= np.sqrt((irL ** 2).sum()); irR /= np.sqrt((irR ** 2).sum())
wet = 10 ** (-21 / 20)
L[:len(v)] += fftconvolve(v, irL)[:len(v)] * wet; R[:len(v)] += fftconvolve(v, irR)[:len(v)] * wet
y = np.stack([L, R], 1); pk = np.abs(y).max()
if pk > 0.98: y *= 0.98 / pk
wavfile.write(out, sr, y.astype(np.float32))
print(f"efectos: ecos en {[w for _, _, w in throws]}, énfasis en {sum(1 for _, _, w in W if nb(w) in hl)} palabras", "| llamada en 'celular'" if any(nb(w) == "celular" for _, _, w in W) else "")
