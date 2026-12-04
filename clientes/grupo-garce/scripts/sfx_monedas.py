"""Suma un tintineo de monedas sintetizado (sin muestras ajenas) a la pista de un video, en los tiempos dados.
Uso: python3 sfx_monedas.py video.mp4 "t1,t2,..." salida.mp4 [nivel_db=-9]
Cada golpe: sacudida grave de bolsillo + 6-8 choques metálicos (parciales inarmónicos) repartidos en ~0,4 s, en estéreo.
El nivel es relativo al pico RMS de la voz; el video se copia sin recomprimir.
"""
import subprocess, sys, numpy as np
from scipy.signal import butter, sosfilt
SR = 48000
src, ts, out = sys.argv[1], [float(x) for x in sys.argv[2].split(",")], sys.argv[3]
lvl = float(sys.argv[4]) if len(sys.argv) > 4 else -9.0
x = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"],
                                 capture_output=True).stdout, np.float32).reshape(-1, 2).copy()
rng = np.random.default_rng(7)


def clink(f0, dur=0.35):
    n = int(dur * SR); t = np.arange(n) / SR; y = np.zeros(n)
    for k, (r, d, a) in enumerate([(1, 18, 1), (1.506, 24, .7), (2.21, 30, .55), (2.84, 38, .4), (3.61, 46, .3), (4.4, 60, .2)]):
        f = f0 * r * (1 + rng.uniform(-0.01, 0.01))
        if f > 19000: continue
        y += a * np.sin(2 * np.pi * f * t + rng.uniform(0, 6.3)) * np.exp(-t * d * rng.uniform(0.8, 1.2))
    click = sosfilt(butter(2, [3000, 12000], "band", fs=SR, output="sos"), rng.standard_normal(n)) * np.exp(-t * 400) * 0.8
    return (y + click) / 2.5


def golpe():
    n = int(0.55 * SR); L = np.zeros(n); R = np.zeros(n); t = np.arange(n) / SR
    shake = sosfilt(butter(2, [2500, 9000], "band", fs=SR, output="sos"), rng.standard_normal(n)) * np.exp(-t * 14) * 0.18
    L += shake; R += shake
    for j in range(rng.integers(6, 9)):
        d = int(abs(rng.normal(0.08, 0.09)) * SR)
        c = clink(rng.uniform(2600, 5200)) * rng.uniform(0.45, 1.0)
        m = min(len(c), n - d); p = rng.uniform(-0.6, 0.6)
        L[d:d + m] += c[:m] * (1 - max(0, p)); R[d:d + m] += c[:m] * (1 + min(0, p))
    return np.stack([L, R], 1)


v = x.mean(1); h = int(0.4 * SR)
vr = max(np.sqrt((v[i:i + h] ** 2).mean()) for i in range(0, len(v) - h, h // 2))  # RMS de la voz en su parte más fuerte
for t in ts:
    g = golpe(); g *= vr * 10 ** (lvl / 20) / (np.sqrt((g[:int(0.25 * SR)] ** 2).mean()) + 1e-9)
    i = int(t * SR); j = min(len(x), i + len(g)); x[i:j] += g[:j - i]
pk = np.abs(x).max()
if pk > 0.98: x *= 0.98 / pk
raw = out + ".wav"
import wave
with wave.open(raw, "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())
subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", src, "-i", raw, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k",
                "-movflags", "+faststart", out], check=True)
print(out, len(ts), "golpes", f"pico {20*np.log10(pk+1e-9):.1f} dBFS")
