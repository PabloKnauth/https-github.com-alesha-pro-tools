"""Limpieza de voz para los videos de Yahir (micrófono de solapa que roza la gorra/chaqueta).
Usage: python3 yahir_voice.py <audio.wav> <words.json> <out.wav> [--thump-db -17]

1. Paso alto 95 Hz, 36 dB/oct, fase cero: su voz va de 107 a 193 Hz (f0 medido); quita el retumbo de 60-90 Hz del roce.
2. Golpes: la banda < 450 Hz se separa (fase cero, low + resto = original) y se limita a `thump-db` solo donde la supera.
   Los inicios normales de sus palabras llegan a -19…-25 dB en esa banda; los golpes del micro a -11…-16 dB, y se bajan `depth` dB por debajo del umbral.
3. Reducción de ruido 0,6 con perfil tomado de sus pausas, y silenciado de ruidos fuera de las palabras
   (margen +0,06 s; última palabra +0,45 s para no comerse la cola).
4. adeclick + EQ + compresión + limitador.
"""
import argparse, json, subprocess
import numpy as np, noisereduce as nr
from scipy.io import wavfile
from scipy.signal import butter, sosfiltfilt, stft, istft
from scipy.ndimage import minimum_filter1d, uniform_filter1d

ap = argparse.ArgumentParser()
ap.add_argument("src"); ap.add_argument("words"); ap.add_argument("out")
ap.add_argument("--thump-db", type=float, default=-10.0)
ap.add_argument("--depth", type=float, default=9.0, help="dB por debajo del umbral a los que se baja el golpe")
a = ap.parse_args()
sr, x = wavfile.read(a.src); x = (x if x.ndim == 1 else x.mean(1)).astype(float) / 32768
W = json.load(open(a.words))

x = sosfiltfilt(butter(6, 95, "high", fs=sr, output="sos"), x)
low = sosfiltfilt(butter(4, 450, "low", fs=sr, output="sos"), x); rest = x - low
st = int(0.005 * sr); n = len(x) // st
L = 20 * np.log10(np.sqrt((low[:n * st].reshape(n, st) ** 2).mean(1)) + 1e-9)
g = np.minimum(0, a.thump_db - a.depth - L)      # dB: baja la banda por debajo del nivel normal de su voz
g = np.where(L > a.thump_db, g, 0)
g = minimum_filter1d(g, 5)                        # ataque: agarra el golpe completo
g = uniform_filter1d(g, 4)                        # suaviza para que no "bombee"
gain = np.repeat(10 ** (g / 20), st); gain = np.concatenate([gain, np.ones(len(x) - len(gain))])
ev = np.where(g < -3)[0]
zones = []
for i in ev:
    t = i * 0.005
    if not zones or t - zones[-1][1] > 0.06: zones.append([t, t, g[i]])
    else: zones[-1][1] = t; zones[-1][2] = min(zones[-1][2], g[i])
print("golpes atenuados:", [(round(s, 2), round(e, 2), f"{d:.0f} dB") for s, e, d in zones])
x = low * gain + rest

# 2b. chasquidos (golpecitos en el micro): salto de banda ancha frente a 10 ms antes y después. Se reparan si caen en
#     una pausa o traen graves (golpe mecánico; las consonantes "k/t" no tienen graves). La reparación solo puede bajar
#     energía: magnitud = mín(original, interpolación log entre los cuadros vecinos), fase original.
f_, t_, Z = stft(x, sr, nperseg=512, noverlap=384); P = 20 * np.log10(np.abs(Z) + 1e-9)
band = (f_ >= 150) & (f_ < 6000); lowb = (f_ >= 20) & (f_ < 150); K = 4
inword = lambda tt: any(s - 0.02 <= tt <= e + 0.02 for s, e, *_ in W)
clicks = []
for i in range(K, len(t_) - K - 2):
    ref = np.maximum(P[:, i - K], P[:, i + K])
    sc = np.median((P[:, i] - ref)[band]); scl = np.median((P[:, i] - ref)[lowb])
    if sc >= 5 and (not inword(t_[i]) or scl >= 1.5) and (not clicks or t_[i] - clicks[-1] > 0.03): clicks.append(t_[i])
for c in clicks:
    i = int(round(c / (t_[1] - t_[0])))
    a0, b0 = i - 3, i + 4
    for k in range(a0 + 1, b0):
        w = (k - a0) / (b0 - a0); tgt = P[:, a0] * (1 - w) + P[:, b0] * w
        red = np.minimum(0, tgt - P[:, k]); Z[:, k] *= 10 ** (red / 20)
x = istft(Z, sr, nperseg=512, noverlap=384)[1][: len(x)]
print("chasquidos reparados:", [round(c, 2) for c in clicks])

# 2c. supresor de transitorios: un pico de 2,5 ms que sobresale > 3 dB del p90 de picos de la voz en ±0,4 s
#     se baja a ese nivel (banda ancha, ataque instantáneo, liberación 15 ms). Doma golpes que comparten tiempo con la voz.
hp = int(0.0025 * sr); m2 = len(x) // hp
pk = 20 * np.log10(np.abs(x[: m2 * hp]).reshape(m2, hp).max(1) + 1e-9)
win = int(0.4 / 0.0025); gdb = np.zeros(m2)
for i in range(m2):
    nb = np.r_[pk[max(0, i - win): max(0, i - 12)], pk[i + 12: i + win]]
    if len(nb) < 20: continue
    ref = np.percentile(nb, 90)
    if pk[i] > ref + 3: gdb[i] = ref + 1 - pk[i]
gdb = uniform_filter1d(minimum_filter1d(gdb, 3), 3)
g2 = np.repeat(10 ** (gdb / 20), hp); g2 = np.concatenate([g2, np.ones(len(x) - len(g2))])
z2 = []
for i in np.where(gdb < -2)[0]:
    tt = i * 0.0025
    if not z2 or tt - z2[-1][0] > 0.05: z2.append([round(tt, 2), round(gdb[i])])
    else: z2[-1][1] = min(z2[-1][1], round(gdb[i]))
print("transitorios domados (s, dB):", z2)
x = x * g2

fr = x[: (len(x) // 480) * 480].reshape(-1, 480); m = len(fr)
lvl = 20 * np.log10(np.sqrt((fr ** 2).mean(1)) + 1e-9)
speech = np.zeros(m, bool)
for k, (s, e, *_) in enumerate(W):
    speech[max(0, int((s - 0.04) * 100)): int((e + (0.45 if k == len(W) - 1 else 0.06)) * 100) + 1] = True
q = np.where(~speech & (lvl < np.percentile(lvl, 30)))[0]
noise = np.concatenate([x[i * 480:(i + 1) * 480] for i in q]) if len(q) > 10 else x[: sr // 4]
y = nr.reduce_noise(y=x, sr=sr, y_noise=noise, prop_decrease=0.6, stationary=True)
fy = y[: m * 480].reshape(m, 480); ly = 20 * np.log10(np.sqrt((fy ** 2).mean(1)) + 1e-9)
gg = np.ones(m); gg[[i for i in range(m) if not speech[i] and ly[i] > -40]] = 0.08
gs = np.repeat(np.convolve(gg, np.ones(3) / 3, "same"), 480); gs = np.concatenate([gs, np.ones(len(y) - len(gs))])
tmp = a.out + ".tmp.wav"
wavfile.write(tmp, sr, (np.clip(y * gs, -1, 1) * 32767).astype(np.int16))
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-af",
                "adeclick,equalizer=f=200:t=q:w=1:g=-2,equalizer=f=3000:t=q:w=1.2:g=2,highshelf=f=9000:g=1.5,"
                "acompressor=threshold=-22dB:ratio=2.5:attack=8:release=120:makeup=2,alimiter=limit=0.9",
                "-ar", "48000", a.out], check=True)
subprocess.run(["rm", "-f", tmp])
