"""Pista original (sin derechos de terceros) de fondo, estilo house suave / lo-fi inmobiliario, al BPM medido en la referencia.
Uso: python3 musica.py salida.wav [segundos] [bpm]
"""
import sys, subprocess, numpy as np
SR = 48000
out = sys.argv[1]; DUR = float(sys.argv[2]) if len(sys.argv) > 2 else 70; BPM = float(sys.argv[3]) if len(sys.argv) > 3 else 117.5
beat = 60 / BPM; N = int(DUR * SR); L = np.zeros((N, 2))
rng = np.random.default_rng(7)


def add(sig, t, pan=0.0, g=1.0):
    i = int(t * SR); j = min(N, i + len(sig))
    if i >= N: return
    s = sig[:j - i] * g
    L[i:j, 0] += s * (1 - max(0, pan)); L[i:j, 1] += s * (1 + min(0, pan))


def env(n, a=0.005, d=0.3):
    t = np.arange(n) / SR
    return np.minimum(1, t / a) * np.exp(-t / d)


def kick():
    n = int(0.35 * SR); t = np.arange(n) / SR
    f = 48 + 90 * np.exp(-t * 30); ph = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(ph) * env(n, 0.002, 0.12)


def hat(open_=False):
    n = int((0.18 if open_ else 0.05) * SR); x = rng.standard_normal(n)
    x = np.diff(np.concatenate([[0], x]))  # paso alto simple
    x = np.diff(np.concatenate([[0], x]))
    return x / 4 * env(n, 0.001, 0.06 if open_ else 0.015)


def clap():
    n = int(0.2 * SR); x = rng.standard_normal(n); x = np.diff(np.concatenate([[0], x]))
    e = np.zeros(n)
    for o in (0, 0.01, 0.022):
        k = int(o * SR); e[k:] += env(n - k, 0.001, 0.05 if o < 0.02 else 0.09)
    return x / 3 * e


def ep(freqs, dur):  # piano eléctrico: seno + armónicos con trémolo leve
    n = int(dur * SR); t = np.arange(n) / SR; s = np.zeros(n)
    for f in freqs:
        s += (np.sin(2 * np.pi * f * t) + 0.25 * np.sin(2 * np.pi * 2 * f * t) * np.exp(-t * 3) + 0.08 * np.sin(2 * np.pi * 3 * f * t) * np.exp(-t * 6))
    return s / len(freqs) * env(n, 0.01, 1.6) * (1 + 0.12 * np.sin(2 * np.pi * 4.5 * t))


def bass(f, dur):
    n = int(dur * SR); t = np.arange(n) / SR
    return (np.sin(2 * np.pi * f * t) + 0.2 * np.sin(2 * np.pi * 2 * f * t)) * env(n, 0.006, dur * 0.6)


m = lambda k: 440 * 2 ** ((k - 69) / 12)
# progresión: Am9 - Fmaj7 - Cmaj7 - G6 (un compás cada una)
prog = [([57, 60, 64, 67, 71], 45), ([53, 57, 60, 64], 41), ([48, 55, 59, 64], 36), ([55, 59, 62, 64], 43)]
bar = 4 * beat; nb = int(DUR / bar) + 1
for b in range(nb):
    t0 = b * bar; ch, root = prog[b % 4]
    intro = b < 2
    for k in range(4):
        tb = t0 + k * beat
        if not intro or k in (0, 2): add(kick(), tb, 0, 0.9 if not intro else 0.6)
        add(hat(), tb + beat / 2, 0.25, 0.55)
        if not intro and k % 2 == 1: add(clap(), tb, -0.1, 0.35)
        if not intro and k == 3: add(hat(True), tb + beat * 0.5, 0.3, 0.3)
    # acordes: en 1 y en el "y" del 2 (síncopa)
    add(ep([m(x) for x in ch], bar * 0.6), t0, -0.15, 0.32)
    add(ep([m(x + 12) for x in ch[1:3]], bar * 0.4), t0 + 1.5 * beat, 0.2, 0.12)
    if not intro:
        for k, off in enumerate((0, 1.5, 2.5, 3.5)):
            add(bass(m(root - 12 + (12 if k == 2 else 0)), beat * 0.9), t0 + off * beat, 0, 0.55)

L /= np.max(np.abs(L)) + 1e-9; L *= 0.8
fade = int(1.5 * SR); L[-fade:] *= np.linspace(1, 0, fade)[:, None]
raw = out + ".raw.wav"
import wave
with wave.open(raw, "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((L * 32767).astype("<i2").tobytes())
# espacio: reverb corta + pegamento suave
subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", raw, "-af",
                "aecho=0.8:0.6:45|83:0.22|0.14,lowpass=f=12000,acompressor=threshold=-14dB:ratio=2:attack=10:release=150,loudnorm=I=-16:TP=-2:LRA=8",
                "-ar", "48000", out], check=True)
print(out, f"{DUR:.1f}s {BPM} BPM")
