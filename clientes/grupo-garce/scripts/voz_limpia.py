"""Voz clara y sin eco para videos hablados (el cliente notó eco y voz poco clara en anuncio3 v5).
Uso: python3 voz_limpia.py clip.mov voz_limpia.wav [taps=12] [retardo=3] [iter=3]
1) WPE (Weighted Prediction Error, desreverberación por predicción lineal retardada en STFT) escrito aquí en numpy:
   quita la cola de la sala sin tocar el sonido directo.
2) Cadena ffmpeg: paso alto 80 Hz, −3 dB en 300 Hz (caja/encierro), +3 dB en 3,2 kHz (presencia/inteligibilidad),
   reducción de ruido leve, de-esser, compresión suave. Pasar el resultado a aplicar.py con --voz (y sin --limpiar-voz).
"""
import subprocess, sys, wave
import numpy as np
from scipy.signal import stft, istft

src, out = sys.argv[1], sys.argv[2]
K = int(sys.argv[3]) if len(sys.argv) > 3 else 12
D = int(sys.argv[4]) if len(sys.argv) > 4 else 3
IT = int(sys.argv[5]) if len(sys.argv) > 5 else 3
SR, NF, HOP = 48000, 1024, 256
x = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-vn", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                                 capture_output=True).stdout, np.float32).astype(np.float64)
_, _, Y = stft(x, SR, nperseg=NF, noverlap=NF - HOP)  # (F, T)
F, T = Y.shape
# matriz de observaciones retardadas: Xd[f, t, k] = Y[f, t - D - k]
Xd = np.zeros((F, T, K), complex)
for k in range(K):
    s = D + k
    Xd[:, s:, k] = Y[:, :T - s]
Z = Y.copy()
for it in range(IT):
    lam = np.maximum(np.abs(Z) ** 2, 1e-10)
    lam = np.maximum(lam, lam.max(1, keepdims=True) * 1e-4)  # evita que el silencio domine
    Wt = 1 / lam
    R = np.einsum("ft,ftk,ftj->fkj", Wt, Xd, Xd.conj())
    P = np.einsum("ft,ftk,ft->fk", Wt, Xd, Y.conj())
    R += np.eye(K)[None] * (np.trace(R, axis1=1, axis2=2).real / K * 1e-3 + 1e-10)[:, None, None]
    G = np.linalg.solve(R, P[..., None])[..., 0]  # (F, K)
    Z = Y - np.einsum("fk,ftk->ft", G.conj(), Xd)
_, z = istft(Z, SR, nperseg=NF, noverlap=NF - HOP)
z = z[:len(x)]
z = z / max(np.abs(z).max(), 1e-9) * 0.9
tmp = out + ".wpe.wav"
with wave.open(tmp, "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((z * 32767).astype("<i2").tobytes())
af = ("highpass=f=80,equalizer=f=300:t=q:w=1.0:g=-3,equalizer=f=3200:t=q:w=0.8:g=3,"
      "afftdn=nr=10:nf=-48,deesser=i=0.35,acompressor=threshold=-20dB:ratio=2.5:attack=8:release=120:makeup=2")
subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", tmp, "-af", af, "-ac", "2", "-ar", str(SR), out], check=True)
print(out, f"WPE taps={K} retardo={D} iter={IT}")
