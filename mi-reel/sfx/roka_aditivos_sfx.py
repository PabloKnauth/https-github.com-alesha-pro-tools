"""Efectos de Moto Roka "No le pongas cualquier aditivo" (MotoRokaAditivos.tsx), SOLO de la biblioteca de myinstants
(mi-reel/sfx/myinstants/, ver index.json). Escribe un WAV estéreo 48 kHz del largo del video, para audio_master.py.

Uso: python3 -I roka_aditivos_sfx.py sfx.wav
"""
import sys, os, numpy as np
from scipy.io import wavfile
from scipy.signal import resample_poly

SR, DUR = 48000, 36.87
LIB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "myinstants")
bed = np.zeros((int(SR * (DUR + 1)), 2), np.float32)
_cache = {}


def load(name):
    if name not in _cache:
        sr, x = wavfile.read(os.path.join(LIB, name + ".wav"))
        isint = np.issubdtype(x.dtype, np.integer)
        x = x.astype(np.float32)
        if isint: x /= 32768.0
        if x.ndim == 1: x = np.stack([x, x], 1)
        if sr != SR: x = resample_poly(x, SR, sr, axis=0).astype(np.float32)
        _cache[name] = x / (np.abs(x).max() + 1e-9)
    return _cache[name]


def put(name, at, db=-6.0, pan=0.0):
    x = load(name) * 10 ** (db / 20)
    l, r = np.cos((pan + 1) * np.pi / 4) * 1.414, np.sin((pan + 1) * np.pi / 4) * 1.414
    i = int(at * SR); n = min(len(x), len(bed) - i)
    bed[i:i + n, 0] += x[:n, 0] * l
    bed[i:i + n, 1] += x[:n, 1] * r


# gancho: centro de control detrás de la persona, sello ✗ NO, 4 aditivos
put("whoosh_2", 0.1, -16); put("whoosh_1", 0.1, -11)
put("impacto_1", 0.74, -8)
for at in [2.76, 2.92, 3.08, 3.24]: put("click_1", at, -13)
put("pop_2", 2.66, -11)
# cortes de escena y entrada de cada tarjeta de producto
for at in [4.6, 8.36, 14.52, 21.96]:
    put("whoosh_1", {8.36: 9.7, 21.96: 22.66}.get(at, at) - 0.08, -10); put("pop_2", {8.36: 9.7, 21.96: 22.66}.get(at, at) + 0.12, -12)
# palabras clave detrás de la persona
for at in [1.24, 4.6, 8.36, 14.52, 21.96, 27.08]:
    put("whoosh_3", at - 0.12, -19)
# checks de función
for at in [5.78, 9.78, 12.2, 16.54, 18.12, 23.18, 23.64]:
    put("pop_1", at, -12)
# resumen: 4 productos entran
put("whoosh_1", 24.7, -11)
for at in [24.86, 25.14, 25.52, 25.84]: put("pop_1", at, -14)
put("ding_1", 27.08, -13)
# notificaciones Moto Roka
for at in [30.0, 32.36]:
    put("pop_2", at, -9); put("ding_1", at + 0.02, -18)
# encuesta final
put("whoosh_1", 33.7, -11)
for k in range(3): put("click_1", 35.0 + 0.45 * k, -15)
put("tada_1", 35.64, -17)

out = bed[:int(SR * DUR)]
pk = np.abs(out).max()
if pk > 0.98: out *= 0.98 / pk
wavfile.write(sys.argv[1], SR, (out * 32767).astype(np.int16))
print("ok", sys.argv[1], f"peak {20*np.log10(np.abs(out).max()+1e-9):.1f} dBFS")
