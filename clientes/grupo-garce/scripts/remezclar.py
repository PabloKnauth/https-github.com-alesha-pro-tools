"""Rehace solo el audio de un video ya renderizado (otra voz, misma música y mismos efectos) y lo pega al video sin re-renderizar.
Uso: python3 remezclar.py out_dir corte.mov voz.wav musica.wav musica_db estilo.json video_sin_audio.mp4 salida.mp4
Repite exactamente la mezcla de aplicar.py: música bajo la voz con compresión de lado + efectos de plan_sfx.json + sonoridad del estilo.
"""
import json, subprocess, sys, os
import numpy as np
sys.path.insert(0, "/home/user/https-github.com-alesha-pro-tools/.claude/skills/replicar-estilo/scripts")
from comun import probe
import mezclar as MZ

o, clip, voz, mus, mdb, est, vid, out = sys.argv[1:9]
mdb = float(mdb)
v = MZ.leer(voz)
g_m = 10 ** ((20 * np.log10(np.percentile(MZ.env5(v.mean(1) if v.ndim > 1 else v), 90) + 1e-9) + mdb
              - 20 * np.log10(np.percentile(MZ.env5(MZ.leer(mus).mean(1)), 90) + 1e-9)) / 20)
vm = out + ".vm.wav"; d0 = probe(clip)["duration"]
subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", voz, "-i", mus, "-filter_complex",
                f"[1:a]atrim=0:{d0 + 0.05:.3f},volume={g_m:.4f},afade=t=out:st={max(0, d0 - 1.2):.3f}:d=1.2[m];"
                "[0:a]asplit[v1][v2];[m][v2]sidechaincompress=threshold=0.03:ratio=3:attack=20:release=350[md];"
                "[v1][md]amix=inputs=2:normalize=0:duration=first[o]", "-map", "[o]", "-ar", "48000", vm], check=True)
snd = json.load(open(est)).get("sonoridad", {})
mz = out + ".mezcla.wav"
MZ.mezclar(vm, json.load(open(os.path.join(o, "plan_sfx.json"))), mz, snd.get("lufs", -14), snd.get("true_peak", -1.2))
subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", vid, "-i", mz, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k",
                "-shortest", "-movflags", "+faststart", out], check=True)
os.remove(vm); print(out)
