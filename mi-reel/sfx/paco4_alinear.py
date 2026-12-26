"""Tiempos por palabra para una voz YA generada (p. ej. Higgsfield/ElevenLabs) contra su guion exacto.
  python3 -I paco4_alinear.py guion.txt voz.mp3 salida.json [--display display.json]
Una línea del guion = una frase ("sent"). Whisper (faster-whisper, ~/.cache/replica/whisper) da tiempos por palabra;
se emparejan con el guion por difflib y las palabras sin pareja se interpolan. Luego las formas habladas se juntan en su
texto en pantalla (display.json: [["novecientos veinticinco", ".925"], …]) como una sola palabra.
Salida: {"duration", "words": [{"w", "s", "e", "sent"}]} (mismo formato que paco_voz.py)."""
import argparse, difflib, json, os, re, subprocess, unicodedata
import numpy as np
from faster_whisper import WhisperModel

ap = argparse.ArgumentParser()
ap.add_argument("guion"); ap.add_argument("voz"); ap.add_argument("out"); ap.add_argument("--display", default="")
a = ap.parse_args()

def norm(s): return re.sub(r"[^a-z0-9ñ]", "", unicodedata.normalize("NFD", s.lower()).replace("\u0303", "~").encode("ascii", "ignore").decode())

lineas = [l.strip() for l in open(a.guion, encoding="utf-8") if l.strip()]
G = [(w, k) for k, l in enumerate(lineas) for w in l.split()]
pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", a.voz, "-f", "f32le", "-ac", "1", "-ar", "16000", "-"], capture_output=True, check=True).stdout
x = np.frombuffer(pcm, np.float32); dur = len(x) / 16000
m = WhisperModel(os.path.expanduser("~/.cache/replica/whisper"), device="cpu", compute_type="int8")
segs, _ = m.transcribe(x, language="es", word_timestamps=True, initial_prompt="Paco, plata, alberca, joyería.")  # el guion entero como prompt hace que Whisper se salte el inicio
Wh = [(w.word.strip(), w.start, w.end) for s in segs for w in s.words if w.word.strip()]

ga, wa = [norm(w) for w, _ in G], [norm(w) for w, _, _ in Wh]
T = [None] * len(G)
for b in difflib.SequenceMatcher(None, ga, wa, autojunk=False).get_matching_blocks():
    for i in range(b.size): T[b.a + i] = (Wh[b.b + i][1], Wh[b.b + i][2])
ok = sum(t is not None for t in T)
if os.environ.get("DBG"): print([G[k][0] for k, t in enumerate(T) if t is None]); print(len(Wh), Wh[:5])
# interpolar huecos entre vecinos conocidos (repartido por longitud de palabra)
i = 0
while i < len(T):
    if T[i] is None:
        j = i
        while j < len(T) and T[j] is None: j += 1
        t0 = T[i - 1][1] if i > 0 else 0.0; t1 = T[j][0] if j < len(T) else dur
        L = [max(1, len(ga[k])) for k in range(i, j)]; tot = sum(L); t = t0
        for k, l in zip(range(i, j), L):
            d = (t1 - t0) * l / tot; T[k] = (t, t + d); t += d
        i = j
    else: i += 1
words = [{"w": w, "s": round(s, 3), "e": round(e, 3), "sent": k} for (w, k), (s, e) in zip(G, T)]

for hab, ver in (json.load(open(a.display, encoding="utf-8")) if a.display else []):
    h = [norm(t) for t in hab.split()]; n = len(h); i = 0
    while i + n <= len(words):
        if [norm(w["w"]) for w in words[i:i + n]] == h:
            cola = re.sub(r"^[\w\u00C0-\u017F]+", "", words[i + n - 1]["w"].split()[-1])  # puntuación final
            words[i:i + n] = [{"w": ver + cola, "s": words[i]["s"], "e": words[i + n - 1]["e"], "sent": words[i]["sent"]}]
        i += 1
json.dump({"duration": round(dur, 3), "words": words}, open(a.out, "w"), ensure_ascii=False, indent=1)
print(f"LISTO {a.out}: {len(words)} palabras, {ok}/{len(G)} alineadas por Whisper ({100 * ok // max(1, len(G))} %), {dur:.1f} s")
