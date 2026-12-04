"""Voz clara y sin eco para videos hablados (el cliente notó eco y voz poco clara en anuncio3 v5).
Uso: python3 voz_limpia.py clip.mov voz_limpia.wav [taps=30] [retardo=1] [iter=3] [rt60=0.8] [sobre=2.0] [piso_db=-20] [mezcla=1.0] [cadena=clara|original]
1) WPE (Weighted Prediction Error, desreverberación por predicción lineal retardada en STFT) escrito aquí en numpy:
   quita la cola de la sala sin tocar el sonido directo.
2) Cadena ffmpeg: paso alto 80 Hz, −3 dB en 300 Hz (caja/encierro), +3 dB en 3,2 kHz (presencia/inteligibilidad),
   reducción de ruido leve, de-esser, compresión suave. Pasar el resultado a aplicar.py con --voz (y sin --limpiar-voz).
"""
import subprocess, sys, wave
import numpy as np
from scipy.signal import stft, istft

src, out = sys.argv[1], sys.argv[2]
K = int(sys.argv[3]) if len(sys.argv) > 3 else 30
D = int(sys.argv[4]) if len(sys.argv) > 4 else 1
IT = int(sys.argv[5]) if len(sys.argv) > 5 else 3
SR, NF, HOP = 48000, 1024, 256  # trama de 5,3 ms: retardo 1 y 30 coeficientes cubren ~5–165 ms (reflexiones tempranas incluidas)
RT60 = float(sys.argv[6]) if len(sys.argv) > 6 else 0.8
OVER = float(sys.argv[7]) if len(sys.argv) > 7 else 2.0   # sobre-resta de la cola tardía
PISO = float(sys.argv[8]) if len(sys.argv) > 8 else -20
WET = float(sys.argv[9]) if len(sys.argv) > 9 else 1.0      # mezcla con la voz original (1 = solo procesada)
CAD = sys.argv[10] if len(sys.argv) > 10 else "clara"      # "original" = cadena ligera de siempre; "clara" = con EQ de presencia  # dB mínimos de ganancia   # reverberación tardía: supresión espectral (Lebart) tras WPE
x = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-vn", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                                 capture_output=True).stdout, np.float32).astype(np.float64)
_, _, Y = stft(x, SR, nperseg=NF, noverlap=NF - HOP)  # (F, T)
F, T = Y.shape
Z = Y.copy()
for f0 in range(0, F, 48):  # por bloques de frecuencia para no agotar la memoria
    Yb = Y[f0:f0 + 48]; Fb = Yb.shape[0]
    Xd = np.zeros((Fb, T, K), complex)  # Xd[f, t, k] = Y[f, t - D - k]
    for k in range(K):
        sft = D + k; Xd[:, sft:, k] = Yb[:, :T - sft]
    Zb = Yb.copy()
    for it in range(IT):
        lam = np.maximum(np.abs(Zb) ** 2, 1e-10)
        lam = np.maximum(lam, lam.max(1, keepdims=True) * 1e-4)
        Wt = 1 / lam
        R = np.einsum("ft,ftk,ftj->fkj", Wt, Xd, Xd.conj())
        P = np.einsum("ft,ftk,ft->fk", Wt, Xd, Yb.conj())
        R += np.eye(K)[None] * (np.trace(R, axis1=1, axis2=2).real / K * 1e-3 + 1e-10)[:, None, None]
        G = np.linalg.solve(R, P[..., None])[..., 0]
        Zb = Yb - np.einsum("fk,ftk->ft", G.conj(), Xd)
    Z[f0:f0 + 48] = Zb
# reverberación tardía (modelo exponencial): PSD tardía = e^(-2·δ·Td) · PSD suavizada retrasada Td; ganancia con piso −12 dB
d = 3 * np.log(10) / RT60; Nd = int(0.03 * SR / HOP)
Pz = np.abs(Z) ** 2; Ps = np.zeros_like(Pz); a_ = np.exp(-2 * d * HOP / SR)
for t in range(1, T): Ps[:, t] = a_ * Ps[:, t - 1] + (1 - a_) * Pz[:, t]
Pl = np.zeros_like(Pz); Pl[:, Nd:] = np.exp(-2 * d * Nd * HOP / SR) * Ps[:, :-Nd]
g = np.clip(1 - OVER * Pl / np.maximum(Pz, 1e-12), 10 ** (PISO / 20), 1)
g = np.apply_along_axis(lambda r: np.convolve(r, np.ones(3) / 3, "same"), 1, g)  # sin "ruido musical"
Z = Z * g
_, z = istft(Z, SR, nperseg=NF, noverlap=NF - HOP)
z = np.pad(z, (0, max(0, len(x) - len(z))))[:len(x)]
z = z * np.sqrt((x ** 2).mean() / max((z ** 2).mean(), 1e-12))  # mismo nivel que la original antes de mezclar
z = WET * z + (1 - WET) * x
z = z / max(np.abs(z).max(), 1e-9) * 0.9
tmp = out + ".wpe.wav"
with wave.open(tmp, "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((z * 32767).astype("<i2").tobytes())
af = "highpass=f=80,afftdn=nr=8:nf=-45,acompressor=threshold=-20dB:ratio=2.5:attack=8:release=120:makeup=2" if CAD == "original" else ("highpass=f=80,equalizer=f=300:t=q:w=1.0:g=-3,equalizer=f=3200:t=q:w=0.8:g=3,"
      "afftdn=nr=10:nf=-48,deesser=i=0.35,acompressor=threshold=-20dB:ratio=2.5:attack=8:release=120:makeup=2")
subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", tmp, "-af", af, "-ac", "2", "-ar", str(SR), out], check=True)
print(out, f"WPE taps={K} retardo={D} iter={IT}")
