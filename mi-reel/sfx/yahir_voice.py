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
y = y * gs

# 3b. micro tapado / rozado por la gorra (la sostiene a la altura del micro de solapa): EQ dinámico que compara cada
#     instante con el timbre típico de SU voz (mediana de cuadros con voz) y corrige la desviación suavizada (~150 ms):
#     graves de más -> se quitan (hasta -12 dB), agudos de menos -> se devuelven (hasta +10 dB). Solo actúa con voz.
f3, t3, Z3 = stft(y, sr, nperseg=2048, noverlap=1536); P3 = np.abs(Z3) ** 2 + 1e-18
dbs = lambda e: 10 * np.log10(e)
EQB = [80, 160, 250, 400, 630, 1000, 1600, 2500, 4000, 6300, 10000]
ref = dbs(P3[(f3 >= 300) & (f3 < 3000)].mean(0))
tw = np.zeros(len(t3), bool)
for s0, e0, *_ in W: tw |= (t3 >= s0) & (t3 <= e0)
voiced3 = tw & (ref > np.percentile(ref[tw], 25))
G3 = np.zeros_like(P3); dev_rep = []
for lo_, hi_ in zip(EQB, EQB[1:]):
    sel = (f3 >= lo_) & (f3 < hi_)
    r = dbs(P3[sel].mean(0)) - ref
    tmpl = np.median(r[voiced3])
    d = np.where(voiced3, r - tmpl, 0.0)
    d = uniform_filter1d(d, 15)                      # ~150 ms
    vw = uniform_filter1d(voiced3.astype(float), 15)
    if hi_ <= 400:   corr = -np.clip(d - 3, 0, 12)    # solo quita retumbo
    elif lo_ >= 1600: corr = np.clip(-d - 2, 0, 10)   # solo devuelve brillo
    else:            corr = np.clip(-d, -4, 4) * 0.5
    corr *= np.clip(vw * 1.5, 0, 1)
    G3[sel] = corr; dev_rep.append((lo_, round(float(corr.min()), 1), round(float(corr.max()), 1)))
y = istft(Z3 * 10 ** (G3 / 20), sr, nperseg=2048, noverlap=1536)[1][: len(y)]
print("EQ dinámico por banda (Hz, mín dB, máx dB):", dev_rep)

# 3e. golpes de manejo (mueve la gorra junto al micro): en cuadros de ~5 ms, si la relación graves(60-350 Hz)/medios
#     supera el p95 de su voz limpia + 2 dB, la banda grave baja ese exceso (ataque inmediato, liberación ~40 ms).
f5, t5, Z5 = stft(y, sr, nperseg=1024, noverlap=768); P5 = np.abs(Z5) ** 2 + 1e-18
lb = (f5 >= 60) & (f5 < 350)
lo5 = 10 * np.log10(P5[lb].sum(0)); mi5 = 10 * np.log10(P5[(f5 >= 500) & (f5 < 4000)].sum(0)); tot5 = 10 * np.log10(P5.sum(0))
r5 = lo5 - mi5
clean5 = (t5 < max(3.0, min(14.0, W[len(W) // 2][0]))) & (tot5 > np.percentile(tot5, 40))
thr5 = np.percentile(r5[clean5], 95) + 2
ex = np.where((r5 > thr5) & (lo5 > np.percentile(lo5, 40)), r5 - thr5, 0)
ex = np.maximum.accumulate(np.c_[ex, np.r_[ex[1:], 0]].max(1)[None, :], axis=0)[0]  # cubre el cuadro siguiente
rel = np.zeros_like(ex)
for i in range(len(ex)): rel[i] = max(ex[i], rel[i - 1] * 0.82 if i else 0)  # liberación ~40 ms
G5 = np.zeros_like(P5); G5[lb] = -np.minimum(rel, 18)[None, :]
y = istft(Z5 * 10 ** (G5 / 20), sr, nperseg=1024, noverlap=768)[1][: len(y)]
zz = []
for tt in t5[rel > 3]:
    if not zz or tt - zz[-1] > 0.08: zz.append(round(float(tt), 2))
print("golpes de manejo atenuados en:", zz)

# 3c. nivelador: volumen de la voz en ventanas de 0,4 s hacia la mediana de toda la toma (-4…+9 dB), suave.
hop = int(0.05 * sr); m3 = len(y) // hop
lv = 20 * np.log10(np.sqrt((y[: m3 * hop].reshape(m3, hop) ** 2).mean(1)) + 1e-9)
tv = np.arange(m3) * 0.05 + 0.025
inw = np.array([any(s0 - 0.05 <= q <= e0 + 0.05 for s0, e0, *_ in W) for q in tv])
act = inw & (lv > np.percentile(lv[inw], 30))
lvs = np.array([np.percentile(lv[max(0, i - 3): i + 4][act[max(0, i - 3): i + 4]], 75) if act[max(0, i - 3): i + 4].any() else np.nan for i in range(m3)])
target = np.nanmedian(lvs)
gl = np.clip(target - lvs, -4, 9); gl = np.where(np.isnan(gl), 0, gl)
gl = uniform_filter1d(gl, 7)
gain3 = np.interp(np.arange(len(y)) / sr, tv, 10 ** (gl / 20))
print("nivelador: subidas > 2 dB en", sorted(set(round(float(q), 1) for q in tv[gl > 2]))[:40])
y = y * gain3

# 3d. nivelación por palabra: palabras de contenido (≥ 0,25 s) más de 2 dB por debajo de la mediana suben hasta 6 dB.
wl = []
for s0, e0, w0, _ in W:
    seg_ = y[int(s0 * sr): int(e0 * sr)]
    if e0 - s0 >= 0.25 and len(seg_): wl.append((s0, e0, 20 * np.log10(np.sqrt((seg_ ** 2).mean()) + 1e-9), w0))
med = np.median([q[2] for q in wl]); gw = np.zeros(len(y)); up = []
for s0, e0, l0, w0 in wl:
    if med - l0 > 2:
        db_ = min(6, med - l0 - 1); i0, i1 = max(0, int((s0 - 0.03) * sr)), min(len(y), int((e0 + 0.05) * sr))  # palabra en 0 s o al final
        ramp = np.minimum(1, np.minimum(np.arange(i1 - i0), np.arange(i1 - i0)[::-1]) / (0.03 * sr))
        gw[i0:i1] = np.maximum(gw[i0:i1], db_ * ramp); up.append((w0, round(db_, 1)))
print("palabras niveladas (+dB):", up)
y = y * 10 ** (gw / 20)
tmp = a.out + ".tmp.wav"
wavfile.write(tmp, sr, (np.clip(y, -1, 1) * 32767).astype(np.int16))
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-af",
                "adeclick,equalizer=f=200:t=q:w=1:g=-2,equalizer=f=3000:t=q:w=1.2:g=2,highshelf=f=9000:g=1.5,"
                "acompressor=threshold=-22dB:ratio=2.5:attack=8:release=120:makeup=2,alimiter=limit=0.9",
                "-ar", "48000", a.out], check=True)
subprocess.run(["rm", "-f", tmp])
