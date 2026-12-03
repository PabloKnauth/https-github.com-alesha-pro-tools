"""Mezcla voz + efectos de la biblioteca extraída de la referencia y normaliza a la sonoridad de la referencia (2 pasadas).
Uso: python3 mezclar.py voz.wav plan_sfx.json salida.wav [--lufs -14 --tp -1.2]
plan_sfx.json: {"biblioteca": dir, "eventos": [{"t": s, "archivo": "ref_whoosh_1", "db": -18, "alinear": "pico"|"inicio"|"fin"}],
                "duracion": s}
El nivel `db` de cada efecto es relativo a la voz (RMS de la voz activa), como lo mide sonido.py en la referencia.
"""
import argparse, json, os, subprocess
import numpy as np
from scipy.io import wavfile

SR = 48000


def leer(p):
    b = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True).stdout
    return np.frombuffer(b, np.float32).reshape(-1, 2).copy()


def rms_activo(x):
    m = x.mean(1); n = len(m) // 2400
    e = np.sqrt((m[:n * 2400].reshape(n, 2400) ** 2).mean(1))
    return float(np.percentile(e[e > 0], 80)) if (e > 0).any() else 1e-3


def mezclar(voz, plan, out, lufs=-14.0, tp=-1.2):
    P = json.load(open(plan)) if isinstance(plan, str) else plan
    v = leer(voz)
    n = max(len(v), int((P.get("duracion", 0) + 1.0) * SR))
    mix = np.zeros((n, 2), np.float32); mix[:len(v)] = v
    vr = rms_activo(v)
    idx = json.load(open(os.path.join(P["biblioteca"], "index.json")))
    cache = {}
    for e in P["eventos"]:
        k = e["archivo"]
        if k not in cache: cache[k] = leer(os.path.join(P["biblioteca"], k + ".wav"))
        s = cache[k]
        sr_ = np.sqrt((s.mean(1) ** 2).mean()) + 1e-9
        # el nivel se refiere al RMS de la parte fuerte del efecto (±60 ms del pico)
        pk = int(idx.get(k, {}).get("peak_at", 0) * SR)
        core = s[max(0, pk - 2880):pk + 2880]
        cr = np.sqrt((core.mean(1) ** 2).mean()) + 1e-9 if len(core) else sr_
        g = vr * 10 ** (e.get("db", -12) / 20) / cr
        off = {"pico": pk, "inicio": 0, "fin": len(s)}.get(e.get("alinear", "pico"), pk)
        i = int(e["t"] * SR) - off
        a, b = max(0, i), min(n, i + len(s))
        if b > a: mix[a:b] += s[a - i:b - i] * g
    tmp = out + ".tmp.wav"
    wavfile.write(tmp, SR, mix)
    # sonoridad: dos pasadas de loudnorm, como la referencia
    j = subprocess.run(["ffmpeg", "-i", tmp, "-af", f"loudnorm=I={lufs}:TP={tp}:LRA=11:print_format=json", "-f", "null", "-"], capture_output=True, text=True).stderr
    m = json.loads(j[j.rindex("{"):j.rindex("}") + 1])
    af = (f"loudnorm=I={lufs}:TP={tp}:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:"
          f"measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", tmp, "-af", af, "-ar", str(SR), out], check=True)
    os.remove(tmp)
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("voz"); ap.add_argument("plan"); ap.add_argument("salida")
    ap.add_argument("--lufs", type=float, default=-14.0); ap.add_argument("--tp", type=float, default=-1.2)
    a = ap.parse_args()
    print(mezclar(a.voz, a.plan, a.salida, a.lufs, a.tp))
