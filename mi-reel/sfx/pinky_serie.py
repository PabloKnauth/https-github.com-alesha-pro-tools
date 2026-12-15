"""Arma un video de la serie Pinky (dic 2026) a partir de varias tomas cortas de la presentadora.

Usage: python3 pinky_serie.py <serie.json> <name> <raw_dir> <tr_dir> <jobs_dir>
serie.json: {"s1": {"parts": [["01"], ["09", 0, 1.32], ["09", 1.66]], "fix": [["periodo.", "pedido."], ...]}, ...}
  parts: id de toma (prefijo del archivo en raw_dir/g*/NN_*.mp4 y de tr_dir/NN.json) y rango opcional (s).
  fix: [texto(s) a buscar, reemplazo(s)] sobre las palabras (secuencias separadas por espacio, sin distinguir mayúsculas).
Por cada toma corrige el final real de la última palabra (Whisper lo da corto) con la envolvente de voz,
corre pinky_prep.py (--pad 0.14 --gap 0.4), une las tomas y deja jobs_dir/<name>/prep/{words,cuts}.json,
voice_raw.wav y public/pinky/<name>/clip.mp4.
"""
import glob, json, os, re, shutil, subprocess, sys
import numpy as np
from scipy.signal import butter, sosfilt

SERIE, NAME, RAW, TR, JOBS = sys.argv[1:6]
S = json.load(open(SERIE))[NAME]
HERE = os.path.dirname(os.path.abspath(__file__))
J = os.path.join(JOBS, NAME); os.makedirs(J + "/parts", exist_ok=True); os.makedirs(J + "/prep", exist_ok=True)

def audio(f, sr=16000):
    return np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"],
                                        capture_output=True).stdout, np.float32)

def speech_end(a, sr, t_last, t_max):
    """Fin real de la voz: último instante (tras t_last-0.2) con energía 300–3400 Hz > piso + 12 dB."""
    x = sosfilt(butter(4, [300, 3400], btype="band", fs=sr, output="sos"), a)
    hop = int(0.01 * sr); e = np.array([np.sqrt(np.mean(x[i:i + hop] ** 2)) + 1e-9 for i in range(0, len(x) - hop, hop)])
    db = 20 * np.log10(e); floor = np.percentile(db, 10)
    i0 = int(max(0, t_last - 0.2) * 100); i1 = min(len(db), int(t_max * 100))
    on = np.where(db[i0:i1] > floor + 12)[0]
    return (i0 + on[-1] + 1) / 100 if len(on) else t_last

parts = []
for k, p in enumerate(S["parts"]):
    cid, t0, t1 = p[0], (p[1] if len(p) > 1 else 0.0), (p[2] if len(p) > 2 else None)
    drop = set(p[3].get("drop", [])) if len(p) > 3 else set()   # palabras a quitar del rango (Whisper corre los tiempos)
    src = glob.glob(f"{RAW}/g*/{cid}_*.mp4")[0]
    W = json.load(open(f"{TR}/{cid}.json"))
    a = audio(src); dur = len(a) / 16000
    hi = t1 if t1 is not None else 1e9
    W = [w for w in W if not (t0 <= (w[0] + w[1]) / 2 < hi and w[2].strip("¿¡.,;:!?").lower() in drop)]
    for w in W:   # palabras que cruzan el borde del rango: se recortan al rango
        if w[1] > t0 + 0.1 and w[0] < t0: w[0] = round(t0, 2)
        if w[0] < hi - 0.05 and w[1] > hi: w[1] = round(hi, 2)
    inr = [w for w in W if t0 <= w[0] < hi]
    lim = t1 if t1 is not None else dur
    end = min(speech_end(a, 16000, inr[-1][1], lim), lim)
    if end > inr[-1][1]: inr[-1][1] = round(end, 2)
    W2 = [w for w in W if w not in inr] + inr
    wf = f"{J}/parts/{k:02d}.words.json"; json.dump(sorted(W2), open(wf, "w"), ensure_ascii=False)
    out = f"{J}/parts/{k:02d}"
    cmd = ["python3", "-I", f"{HERE}/pinky_prep.py", src, wf, out, "--pad", os.environ.get("PINKY_PAD", "0.14"), "--gap", os.environ.get("PINKY_GAP", "0.4"), "--from", str(t0)]
    if t1 is not None: cmd += ["--to", str(t1)]
    r = subprocess.run(cmd, capture_output=True, text=True, stdin=subprocess.DEVNULL)
    if r.returncode: sys.exit(r.stderr)
    print(f"{cid}: {r.stdout.strip()}")
    parts.append(out)

words, cuts, off, lst = [], [], 0.0, []
for i, p in enumerate(parts):
    d = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p + "/clip.mp4"],
                             capture_output=True, text=True).stdout)
    words += [[round(w[0] + off, 3), round(w[1] + off, 3), w[2], w[3]] for w in json.load(open(p + "/words.json"))]
    cuts += [round(c + off, 3) for c in json.load(open(p + "/cuts.json"))]
    off += d
    if i < len(parts) - 1: cuts.append(round(off, 3))
    lst.append(f"file '{os.path.abspath(p)}/clip.mp4'")
open(f"{J}/parts/list.txt", "w").write("\n".join(lst) + "\n")
subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", f"{J}/parts/list.txt",
                "-c", "copy", f"{J}/clip.mp4"], check=True)

# correcciones de texto (Whisper)
PUN = "¿¡.,;:!?"
def core(w): return w.strip(PUN).lower()
def match(tok, w):   # un token con puntuación exige la misma puntuación; sin ella, compara solo el núcleo
    return w.lower() == tok.lower() if any(c in PUN for c in tok) else core(w) == core(tok)
for find, rep in S.get("fix", []):
    f, r = find.split(" "), rep.split(" ")
    i = 0
    while i <= len(words) - len(f):
        if all(match(t, x[2]) for t, x in zip(f, words[i:i + len(f)])):
            r2 = list(r)
            tail = words[i + len(f) - 1][2][len(words[i + len(f) - 1][2].rstrip(PUN)):]
            head = words[i][2][:len(words[i][2]) - len(words[i][2].lstrip(PUN))]
            if not any(c in PUN for c in f[-1]) and not any(c in PUN for c in r2[-1]): r2[-1] += tail
            if not any(c in PUN for c in f[0]) and not any(c in PUN for c in r2[0]): r2[0] = head + r2[0]
            s0, s1 = words[i][0], words[i + len(f) - 1][1]; step = (s1 - s0) / len(r2)
            new = [[round(s0 + j * step, 3), round(s0 + (j + 1) * step, 3), x, 0.95] for j, x in enumerate(r2)]
            if len(f) == len(r2): new = [[words[i + j][0], words[i + j][1], x, 0.95] for j, x in enumerate(r2)]
            words[i:i + len(f)] = new; i += len(r2)
        else:
            i += 1
json.dump(words, open(f"{J}/prep/words.json", "w"), ensure_ascii=False)
json.dump(sorted(cuts), open(f"{J}/prep/cuts.json", "w"))
pub = os.path.join(HERE, "..", "public", "pinky", NAME); os.makedirs(pub, exist_ok=True)
shutil.copy(f"{J}/clip.mp4", f"{pub}/clip.mp4")
subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", f"{J}/clip.mp4", "-ac", "1", "-ar", "48000", f"{J}/voice_raw.wav"], check=True)
print(f"{NAME}: {off:.1f}s, {len(cuts)} cortes | " + " ".join(w[2] for w in words))
