"""Mezcla de audio de Paco .925 v2: voz (con retardo de apertura) + música original (paco_musica.py) que baja sola
cuando habla la voz + efectos SOLO de la biblioteca myinstants (sfx/myinstants/<nombre>.wav) en los tiempos de props.

  python3 -I paco_mezcla.py props.json voz.wav musica.wav salida.wav [--musica-db -4] [--lufs -14]
"""
import argparse, json, os, subprocess, tempfile
import numpy as np
from scipy.io import wavfile
from scipy.signal import resample_poly
from scipy.ndimage import maximum_filter1d, uniform_filter1d

ap = argparse.ArgumentParser()
ap.add_argument("props"); ap.add_argument("voz"); ap.add_argument("musica"); ap.add_argument("out")
ap.add_argument("--musica-db", type=float, default=-4.0); ap.add_argument("--lufs", type=float, default=-14.0)
ap.add_argument("--duck", type=float, default=9.0, help="dB que baja la música mientras habla la voz")
a = ap.parse_args()
SR = 48000
P = json.load(open(a.props))
LIB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "myinstants")


def load(p):
    sr, x = wavfile.read(p)
    isint = np.issubdtype(x.dtype, np.integer)
    x = x.astype(np.float32)
    if isint: x /= 32768.0
    if x.ndim == 1: x = np.stack([x, x], 1)
    if sr != SR: x = resample_poly(x, SR, sr, axis=0).astype(np.float32)
    return x


N = int(P["duration"] * SR)
# voz: ecualización cálida + compresión suave (ffmpeg) y retardo de apertura
tmp = tempfile.mkdtemp()
vp = os.path.join(tmp, "v.wav")
subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", a.voz, "-af",
                "highpass=f=80,equalizer=f=220:t=q:w=1:g=1.5,equalizer=f=3200:t=q:w=1.2:g=2.5,"
                "acompressor=threshold=0.12:ratio=2.5:attack=8:release=120:makeup=1.6", "-ar", str(SR), "-ac", "2", vp], check=True)
v = load(vp)
voice = np.zeros((N, 2), np.float32)
o = int(P.get("offset", 0) * SR); n = min(len(v), N - o)
voice[o:o + n] = v[:n]
# música con ducking por envolvente de la voz (−9 dB al hablar, ataque/relajación suaves)
m = load(a.musica)
mus = np.zeros((N, 2), np.float32); mus[:min(N, len(m))] = m[:N]
env = np.abs(voice).mean(1)
env = maximum_filter1d(env, int(0.25 * SR))
env = uniform_filter1d(env, int(0.18 * SR))
talk = np.clip(env / 0.04, 0, 1)
gain = 10 ** ((a.musica_db - a.duck * talk) / 20)
mus *= gain[:, None]
# efectos
fx = np.zeros((N, 2), np.float32)
cache = {}
for s in P.get("sfx", []):
    x = cache.setdefault(s["src"], load(os.path.join(LIB, s["src"] + ".wav")))
    x = x / (np.abs(x).max() + 1e-9) * s.get("vol", 0.6) * 0.5
    i = int(s["t"] * SR)
    if i >= N: continue
    k = min(len(x), N - i); fx[i:i + k] += x[:k]
mix = voice + mus + fx
raw = os.path.join(tmp, "mix.wav")
wavfile.write(raw, SR, (np.clip(mix, -1, 1) * 32767).astype(np.int16))
subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", raw, "-af", f"loudnorm=I={a.lufs}:TP=-1.5:LRA=9", "-ar", str(SR), a.out], check=True)
print("ok", a.out)
