"""Transcribe por tramos de voz (energía) para ver tomas repetidas. Uso: trozos.py clip out.json [pausa]"""
import sys, json, numpy as np
sys.path.insert(0, "/home/user/https-github.com-alesha-pro-tools/.claude/skills/replicar-estilo/scripts")
from comun import audio, whisper_model_path
from faster_whisper import WhisperModel
src, out = sys.argv[1], sys.argv[2]; P = float(sys.argv[3]) if len(sys.argv) > 3 else 0.35
y = audio(src, 16000).astype(np.float32); win = 160
k = len(y)//win; db = 20*np.log10(np.sqrt((y[:k*win].reshape(k, win)**2).mean(1))+1e-9)
db = np.convolve(db, np.ones(5)/5, mode="same")
piso = np.percentile(db, 10); thr = piso + 0.35*(np.percentile(db, 95)-piso)
act = db > thr; segs = []; i = 0
while i < k:
    if act[i]:
        j = i
        while j < k and act[j]: j += 1
        segs.append([i*0.01, j*0.01]); i = j
    else: i += 1
M = []
for s in segs:
    if M and s[0]-M[-1][1] < P: M[-1][1] = s[1]
    else: M.append(s)
M = [m for m in M if m[1]-m[0] > 0.12]
mod = WhisperModel(whisper_model_path(), compute_type="int8"); R = []
for a, b in M:
    a0 = max(0, a-0.15); b0 = min(len(y)/16000, b+0.15)
    seg, _ = mod.transcribe(y[int(a0*16000):int(b0*16000)], language="es", word_timestamps=True,
        initial_prompt="Grupo Garce, lona, Casa Esencia, amenidades, propiedad.", vad_filter=False, condition_on_previous_text=False)
    ws = [[round(a0+w.start, 2), round(a0+w.end, 2), w.word.strip(), round(w.probability, 2)] for s_ in seg for w in s_.words]
    R.append({"t0": round(a, 2), "t1": round(b, 2), "words": ws})
    print(f"{a:6.2f}-{b:6.2f} {' '.join(w[2] for w in ws)}", flush=True)
json.dump(R, open(out, "w"), ensure_ascii=False)
