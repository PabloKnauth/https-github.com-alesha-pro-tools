"""Montaje a ritmo, exacto al cuadro: cada toma dura los cuadros entre dos cortes (tiempos de la canción).
Uso: python3 montaje.py spec.json
spec: {"salida": "...mp4", "fuentes": {"k": {"clip": "...", "vf": "crop=..."}},
       "cortes": [0, 1.09, ...fin], "tomas": [["k", inicio_en_fuente], ...] (una por intervalo),
       "audio": {"archivo": "...", "desde": 0, "fade": 0.8}}
Imagen: LUT HLG->SDR del iPhone (no cambia la luz) + vf de la fuente (p. ej. recorte para quitar la burbuja) + 1080x1920 lanczos.
"""
import json, subprocess, sys
sys.path.insert(0, "/home/user/https-github.com-alesha-pro-tools/.claude/skills/replicar-estilo/scripts")
from comun import probe, hdr_filter

LUT = "/home/user/https-github.com-alesha-pro-tools/mi-reel/sfx/luts/iphone_hlg2sdr.cube"
FPS = 30

sp = json.load(open(sys.argv[1]))
C = sp["cortes"]; T = sp["tomas"]; assert len(T) == len(C) - 1, (len(T), len(C))
fr = [round(c * FPS) for c in C]
meta = {k: probe(f["clip"]) for k, f in sp["fuentes"].items()}
cmd = ["ffmpeg", "-y", "-v", "error"]; fc = []
for j, (k, s) in enumerate(T):
    n = fr[j + 1] - fr[j]; f = sp["fuentes"][k]
    cmd += ["-ss", f"{s:.3f}", "-t", f"{n / FPS + 0.5:.3f}", "-i", f["clip"]]
    vf = hdr_filter(meta[k], LUT) + (f.get("vf", "") + "," if f.get("vf") else "")
    fc.append(f"[{j}:v]{vf}scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,crop=1080:1920,fps={FPS},"
              f"trim=end_frame={n},setpts=PTS-STARTPTS,format=yuv420p[v{j}]")
fc.append("".join(f"[v{j}]" for j in range(len(T))) + f"concat=n={len(T)}:v=1:a=0[v]")
A = sp["audio"]; dur = fr[-1] / FPS
cmd += ["-ss", str(A.get("desde", 0)), "-i", A["archivo"]]
fc.append(f"[{len(T)}:a]atrim=0:{dur:.3f},asetpts=PTS-STARTPTS,afade=t=out:st={dur - A.get('fade', 0.8):.3f}:d={A.get('fade', 0.8)},aresample=48000[a]")
open(sp["salida"] + ".filter", "w").write(";\n".join(fc))
cmd += ["-filter_complex_script", sp["salida"] + ".filter", "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-crf", str(sp.get("crf", 12)),
        "-preset", "slow", "-pix_fmt", "yuv420p", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
        "-c:a", sp.get("acodec", "aac"), "-b:a", "256k", sp["salida"]]
subprocess.run(cmd, check=True)
print(sp["salida"], f"{len(T)} tomas, {dur:.2f} s")
