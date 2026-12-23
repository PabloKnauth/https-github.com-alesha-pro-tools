"""Narración gratuita (Piper, o Kokoro con --voz kokoro:ef_dora / kokoro:em_alex — más natural, v2 dic 2026) + tiempos por palabra alineados al guion exacto.

  python3 -I paco_voz.py guion.txt salida_base --voz es_MX-claude-high [--speed 0.8] [--pausa 0.22]
  → salida_base.wav  y  salida_base.json  {"duration", "words": [{"w","s","e","sent"}]}

Cada línea del guion se sintetiza por separado (límites de frase exactos). Dentro de cada frase los
tiempos salen de Whisper sobre ese clip corto; si no alinea bien (< 80 %), se reparten por sílabas.
El texto en pantalla es siempre el del guion; las formas habladas se reescriben (pe hache → pH …).
Modelos: ~/.cache/piper/<voz>.onnx (huggingface rhasspy/piper-voices) y ~/.cache/replica/whisper.
"""
import argparse
import difflib
import json
import os
import re
import subprocess
import sys
import tempfile
import unicodedata
import wave

import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument("guion")
ap.add_argument("out")
ap.add_argument("--voz", default="es_MX-claude-high")
ap.add_argument("--speed", type=float, default=0.8, help="length-scale de Piper (<1 = más rápido)")
ap.add_argument("--pausa", type=float, default=0.22)
ap.add_argument("--display", default="", help="json [[forma hablada, texto en pantalla], ...] extra (otros clientes)")
a = ap.parse_args()

DISPLAY = [
    ("noventa y dos punto cinco por ciento", "92.5 %"),
    ("siete punto cinco por ciento", "7.5 %"),
    ("cien por ciento", "100 %"),
    ("joyería paco punto com", "joyeriapaco.com"),
    ("novecientos veinticinco", ".925"),
    ("pe hache", "pH"),
]
if a.display: DISPLAY = [tuple(x) for x in json.load(open(a.display, encoding="utf-8"))] + DISPLAY


def norm(w):
    w = unicodedata.normalize("NFD", w.lower())
    return re.sub(r"[^a-z0-9ñ]", "", "".join(c for c in w if unicodedata.category(c) != "Mn"))


def syl(w):
    return max(1, len(re.findall(r"[aeiouáéíóúü]+", w.lower())))


def read_wav(p):
    with wave.open(p) as f:
        sr = f.getframerate()
        x = np.frombuffer(f.readframes(f.getnframes()), np.int16).astype(np.float32) / 32768
    return x, sr


sents = [s.strip() for s in open(a.guion, encoding="utf-8").read().split("\n") if s.strip()]
model = os.path.expanduser(f"~/.cache/piper/{a.voz}.onnx")
tmp = tempfile.mkdtemp()
clips, sr = [], 22050
if a.voz.startswith("kokoro:"):  # Kokoro corre en su venv; una llamada para todas las líneas
    subprocess.run(["/root/.venvs/tts/bin/python", "-I", os.path.join(os.path.dirname(os.path.abspath(__file__)), "paco_kokoro.py"),
                    a.guion, tmp, "--voz", a.voz.split(":", 1)[1], "--speed", str(a.speed)], check=True, capture_output=True)
for i, s in enumerate(sents):
    p = os.path.join(tmp, f"{i}.wav")
    if not a.voz.startswith("kokoro:"):
        subprocess.run([sys.executable, "-m", "piper", "-m", model, "-f", p, "--length-scale", str(a.speed)], input=s.encode(), check=True, capture_output=True)
    x, sr = read_wav(p)
    nz = np.where(np.abs(x) > 0.01)[0]  # recorta silencio de los extremos
    x = x[max(0, nz[0] - int(0.03 * sr)): nz[-1] + int(0.06 * sr)] if len(nz) else x
    clips.append(x)

from faster_whisper import WhisperModel

wm = WhisperModel(os.path.expanduser("~/.cache/replica/whisper"), device="cpu", compute_type="int8")
words, audio, t0, report = [], [], 0.0, []
for i, (s, x) in enumerate(zip(sents, clips)):
    toks = s.split()
    dur = len(x) / sr
    x16 = np.interp(np.arange(0, len(x), sr / 16000), np.arange(len(x)), x).astype(np.float32)
    segs, _ = wm.transcribe(x16, language="es", word_timestamps=True, initial_prompt=s, beam_size=5, vad_filter=False, condition_on_previous_text=False)
    heard = [(w.word.strip(), w.start, w.end) for sg in segs for w in sg.words]
    A, B = [norm(w) for w in toks], [norm(w) for w, _, _ in heard]
    sm = difflib.SequenceMatcher(a=A, b=B, autojunk=False)
    times = [None] * len(toks)
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            for k in range(i2 - i1):
                times[i1 + k] = heard[j1 + k][1:]
    ok = sum(t is not None for t in times) / len(toks)
    if ok < 0.8:  # reparto por sílabas en toda la frase
        tot = sum(syl(w) for w in toks)
        acc = 0.0
        for k, w in enumerate(toks):
            times[k] = (dur * acc / tot, dur * (acc + syl(w)) / tot)
            acc += syl(w)
    else:  # huecos sueltos: entre vecinos
        for k in range(len(toks)):
            if times[k] is None:
                prev = next((times[j][1] for j in range(k - 1, -1, -1) if times[j]), 0.0)
                nxt = next((times[j][0] for j in range(k + 1, len(toks)) if times[j]), dur)
                times[k] = (prev, max(prev + 0.05, nxt))
    report.append(f"{i}:{ok:.0%}")
    for w, (s0, s1) in zip(toks, times):
        words.append({"w": w, "s": round(t0 + min(s0, dur), 3), "e": round(t0 + min(s1, dur), 3), "sent": i})
    audio.append(x)
    gap = a.pausa if i < len(sents) - 1 else 0.4
    audio.append(np.zeros(int(gap * sr), np.float32))
    t0 += dur + gap

# Formas escritas.
outw, i = [], 0
while i < len(words):
    hit = None
    for spoken, shown in DISPLAY:
        sp = spoken.split()
        seg = words[i:i + len(sp)]
        if len(seg) == len(sp) and [norm(x["w"]) for x in seg] == [norm(x) for x in sp]:
            tail = re.sub(r"^.*?([.,;:?!]*)$", r"\1", seg[-1]["w"])
            hit = {"w": shown + tail, "s": seg[0]["s"], "e": seg[-1]["e"], "sent": seg[0]["sent"]}
            i += len(sp)
            break
    outw.append(hit or words[i])
    i += 0 if hit else 1

y = np.concatenate(audio)
y = y / max(1e-6, np.abs(y).max()) * 0.89
with wave.open(a.out + ".wav", "wb") as f:
    f.setnchannels(1)
    f.setsampwidth(2)
    f.setframerate(sr)
    f.writeframes((y * 32767).astype(np.int16).tobytes())
json.dump({"duration": round(len(y) / sr, 3), "words": outw}, open(a.out + ".json", "w"), ensure_ascii=False, indent=1)
print(f"{os.path.basename(a.out)}: {len(y) / sr:.1f}s, alineación por frase {' '.join(report)}")
