"""Sintetiza cada línea de un guion con Kokoro (ONNX, Apache-2.0, gratis y local) en español latino (es-419).
Corre en el venv /root/.venvs/tts (pip install kokoro-onnx soundfile). Modelo: ~/.cache/kokoro/ (GitHub releases
thewh1teagle/kokoro-onnx model-files-v1.0). Voces: ef_dora (femenina), em_alex / em_santa (masculinas).

  /root/.venvs/tts/bin/python -I paco_kokoro.py guion.txt dir_salida --voz ef_dora [--speed 1.0]
  → dir_salida/0.wav, 1.wav … (24 kHz mono, una por línea)
"""
import argparse, os
import soundfile as sf
from kokoro_onnx import Kokoro

ap = argparse.ArgumentParser()
ap.add_argument("guion"); ap.add_argument("out"); ap.add_argument("--voz", default="ef_dora")
ap.add_argument("--speed", type=float, default=1.0)
a = ap.parse_args()
C = os.path.expanduser("~/.cache/kokoro")
k = Kokoro(f"{C}/kokoro-v1.0.onnx", f"{C}/voices-v1.0.bin")
os.makedirs(a.out, exist_ok=True)
lines = [s.strip() for s in open(a.guion, encoding="utf-8").read().split("\n") if s.strip()]
for i, s in enumerate(lines):
    y, sr = k.create(s, voice=a.voz, speed=a.speed, lang="es-419")
    sf.write(os.path.join(a.out, f"{i}.wav"), y, sr, subtype="PCM_16")
print("ok", len(lines))
