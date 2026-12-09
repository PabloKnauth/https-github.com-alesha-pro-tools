"""Quita el ruido de fondo de la voz de Yahir (tienda, eco, aire) separándola con MDX-Net Kim_Vocal_2 antes de yahir_voice.py.
En el tier list el ruido en las pausas pasó de -1…-7 dB bajo la voz a ~-38 dB. Uso: python3 separar_voz.py entrada.wav salida.wav
(mono 48 kHz). El nivel baja ~8 dB: yahir_voice.py lo nivela después."""
import sys, numpy as np, soundfile as sf
from scipy.signal import resample_poly
sys.path.insert(0, "/home/user/https-github.com-alesha-pro-tools/.claude/skills/replicar-estilo/scripts")
from comun import separar_voz
v, _ = separar_voz(sys.argv[1], cache=False)
m = resample_poly(v.mean(0), 160, 147).astype(np.float32)  # 44,1 -> 48 kHz
m *= 10 ** (-1 / 20) / max(1e-6, np.abs(m).max())          # pico a -1 dBFS
sf.write(sys.argv[2], m, 48000); print("voz separada", len(m) / 48000, "s")
