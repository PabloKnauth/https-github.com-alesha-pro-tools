"""Efectos de la v2 de Moto Roka "¿en manos de cualquiera?" (MotoRokaCalidad2.tsx), SOLO de la biblioteca de myinstants
(mi-reel/sfx/myinstants/, ver index.json). Escribe un WAV estéreo 48 kHz del largo del video, para audio_master.py.

Uso: python3 -I roka_calidad2_sfx.py sfx.wav
"""
import sys, os, numpy as np
from scipy.io import wavfile
from scipy.signal import resample_poly

SR, DUR = 48000, 34.97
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


# entradas de widgets (whoosh corto) — mismos tiempos que los Float de la plantilla
for at, pan in [(0.92, 0), (3.64, 0), (9.78, -0.4), (14.52, 0), (18.42, 0), (22.48, 0), (26.78, 0), (32.12, 0)]:
    put("whoosh_1", at - 0.05, -11, pan)
put("whoosh_3", 10.55, -15, 0.5)            # píldora "nuestro equipo"
# centro de control detrás de la persona
put("whoosh_2", 0.05, -16); put("whoosh_2", 26.75, -16)
for at in [0.64, 2.4, 2.6, 2.8, 27.46, 27.9, 28.4, 28.74]:
    put("click_1", at, -13)
put("ding_1", 30.4, -12)                    # "En buenas manos · Activado"
# sello ¡NOSOTROS TAMPOCO!
put("impacto_1", 2.28, -8)
# palabras clave detrás de la persona: soplido suave
for at in [1.26, 3.64, 6.02, 10.26, 11.26, 15.2, 17.24, 26.02, 30.4, 32.32]:
    put("whoosh_3", at - 0.12, -19)
# checks
for at in [6.02, 10.26, 11.26, 14.74, 16.36, 22.48, 22.94, 23.92]:
    put("pop_1", at, -12)
# precio $499
put("subida_1", 20.1, -15); put("kaching_1", 20.58, -9); put("monedas_1", 20.75, -16)
# barra de progreso → 100 %
put("subida_1", 25.0, -17); put("ding_1", 26.16, -13)
# día elegido en la agenda
put("pop_2", 27.46, -10)
# notificaciones del cierre
for at in [31.52, 32.72, 33.62]:
    put("pop_2", at, -9); put("ding_1", at + 0.02, -18)
put("tada_1", 33.74, -17)                   # CTA

out = bed[:int(SR * DUR)]
pk = np.abs(out).max()
if pk > 0.98: out *= 0.98 / pk
wavfile.write(sys.argv[1], SR, (out * 32767).astype(np.int16))
print("ok", sys.argv[1], f"peak {20*np.log10(np.abs(out).max()+1e-9):.1f} dBFS")
