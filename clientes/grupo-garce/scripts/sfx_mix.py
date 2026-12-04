"""Mezcla del montaje: canción del cliente (desde 0 s) + efectos sintetizados aquí (sin derechos de terceros):
whoosh en barridos/zooms, golpe en sacudidas RGB, impacto en el drop, subida (riser) antes del drop.
Uso: python3 sfx_mix.py cancion.mp3 sfx.json dur salida.wav
"""
import json, subprocess, sys, numpy as np
from scipy.signal import butter, sosfilt
SR = 48000
song, ev, DUR, out = sys.argv[1], json.load(open(sys.argv[2])), float(sys.argv[3]), sys.argv[4]
x = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", song, "-t", str(DUR + 0.5), "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"],
                                 capture_output=True).stdout, np.float32).reshape(-1, 2).copy()
N = int(DUR * SR); x = x[:N] if len(x) >= N else np.pad(x, ((0, N - len(x)), (0, 0)))
rng = np.random.default_rng(3)
mus_rms = np.sqrt((x ** 2).mean())


def bp(sig, lo, hi):
    return sosfilt(butter(2, [lo, hi], btype="band", fs=SR, output="sos"), sig)


def whoosh(d=0.42):
    n = int(d * SR); t = np.arange(n) / SR; w = rng.standard_normal(n)
    out = np.zeros(n)
    for i in range(0, n, 1024):  # barrido de banda: grave → agudo → grave, pico en el centro
        k = i / n; fc = 400 + 3800 * np.sin(np.pi * k) ** 2
        seg = w[max(0, i - 2048):i + 1024]; y = bp(seg, fc * 0.6, min(fc * 1.6, 20000))[-min(1024, n - i):]
        out[i:i + len(y)] = y
    env = np.sin(np.pi * t / d) ** 2.2
    return out * env / (np.abs(out).max() + 1e-9)


def golpe():
    n = int(0.35 * SR); t = np.arange(n) / SR
    f = 55 + 120 * np.exp(-t * 28); body = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 11)
    snap = bp(rng.standard_normal(n), 1500, 7000) * np.exp(-t * 60) * 0.5
    return (body + snap) / 1.3


def impacto():
    n = int(1.6 * SR); t = np.arange(n) / SR
    f = 42 + 70 * np.exp(-t * 9); sub = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 2.6)
    nz = bp(rng.standard_normal(n), 300, 9000) * np.exp(-t * 7) * 0.45
    return (sub + nz) / 1.2


def riser(d):
    n = int(d * SR); t = np.arange(n) / SR; k = t / d
    nz = rng.standard_normal(n); y = np.zeros(n)
    for i in range(0, n, 1024):
        fc = 500 + 7000 * (i / n) ** 1.6; seg = nz[max(0, i - 2048):i + 1024]
        yy = bp(seg, fc * 0.7, min(fc * 1.5, 20000))[-min(1024, n - i):]; y[i:i + len(yy)] = yy
    tone = np.sin(2 * np.pi * np.cumsum(220 * 2 ** (2 * k)) / SR) * 0.25
    return (y / (np.abs(y).max() + 1e-9) + tone) * k ** 2.2


GEN = {"whoosh": (whoosh, -0.20, 0.30), "golpe": (golpe, 0.0, 0.42), "impacto": (impacto, 0.0, 0.75), "riser": (None, 0.0, 0.32)}
fx = np.zeros((N, 2))
for e in ev:
    kind = e["tipo"]; g, off, lvl = GEN[kind]
    s = riser(e.get("dur", 1.4)) if kind == "riser" else g()
    i = int((e["t"] + off) * SR)
    if kind == "riser": i = int(e["t"] * SR)
    if i < 0: s = s[-i:]; i = 0
    j = min(N, i + len(s)); s = s[:j - i]
    pan = 0.25 if kind == "whoosh" and (int(e["t"] * 10) % 2) else -0.25 if kind == "whoosh" else 0
    s = s * lvl * mus_rms / (np.sqrt((s ** 2).mean()) + 1e-9) * 0.9
    fx[i:j, 0] += s * (1 - max(0, pan)); fx[i:j, 1] += s * (1 + min(0, pan))
mix = x + fx
fo = int(0.8 * SR); mix[-fo:] *= np.linspace(1, 0, fo)[:, None] ** 1.5
raw = out + ".raw.wav"
import wave
pk = np.abs(mix).max(); mix = mix / max(pk, 1e-9) * 0.9
with wave.open(raw, "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix * 32767).astype("<i2").tobytes())
subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", raw, "-af", "loudnorm=I=-14:TP=-1.2:LRA=9", "-ar", str(SR), out], check=True)
print(out, len(ev), "efectos")
