"""Prepara cada toma del montaje a ritmo como archivo propio, exacto al cuadro (30 fps, 1080x1920).
Uso: python3 tomas.py spec.json carpeta_salida
spec: {"fuentes": {"k": {"clip": "...", "vf": "crop=..."}},
       "tomas": [{"id": "s01", "k": "amen", "ini": 17.0, "cuadros": 43, "vel": 1.0 | [v0, v1] (rampa), "brillo": {zona hsv opcional}}]}
Imagen: LUT HLG->SDR del iPhone (no cambia la luz) + vf de la fuente + escala lanczos. Rampa: la velocidad pasa de v0 a v1
linealmente en el tiempo de salida (setpts con la inversa de la integral). Fuentes de 60 fps a vel 0.5 = cámara lenta real.
"""
import json, os, subprocess, sys, math
sys.path.insert(0, "/home/user/https-github.com-alesha-pro-tools/.claude/skills/replicar-estilo/scripts")
from comun import probe, hdr_filter

LUT = "/home/user/https-github.com-alesha-pro-tools/mi-reel/sfx/luts/iphone_hlg2sdr.cube"
ZONAS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "zonas.py")
FPS = 30
sp = json.load(open(sys.argv[1])); od = sys.argv[2]; os.makedirs(od, exist_ok=True)
meta = {k: probe(f["clip"]) for k, f in sp["fuentes"].items()}
for t in sp["tomas"]:
    f = sp["fuentes"][t["k"]]; n = t["cuadros"]; D = n / FPS; v = t.get("vel", 1.0)
    if isinstance(v, list):
        r0, r1 = v; k = (r1 - r0) / D
        need = r0 * D + k * D * D / 2
        pts = f"(-{r0}+sqrt({r0 * r0}+2*{k}*T))/{k}/TB" if abs(k) > 1e-6 else f"T/{r0}/TB"
    else:
        need = v * D; pts = f"T/{v}/TB"
    vf = hdr_filter(meta[t["k"]], LUT) + (f["vf"] + "," if f.get("vf") else "")
    vf += (f"scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,crop=1080:1920,setpts={pts},fps={FPS},"
           f"trim=end_frame={n},setpts=PTS-STARTPTS,format=yuv420p")
    out = os.path.join(od, t["id"] + ".mp4")
    cmd = ["ffmpeg", "-y", "-v", "error", "-ss", f"{t['ini']:.3f}", "-t", f"{need + 0.4:.3f}", "-i", f["clip"], "-vf", vf, "-an",
           "-c:v", "libx264", "-crf", "8", "-preset", "slow", "-pix_fmt", "yuv420p",
           "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", out]
    subprocess.run(cmd, check=True)
    if t.get("brillo"):
        z = dict(t["brillo"]); z.setdefault("t0", 0.0); z.setdefault("t1", D); z.setdefault("tk", D / 2)
        zj = out + ".zona.json"; json.dump([z], open(zj, "w"))
        tmp = out + ".z.mp4"
        subprocess.run(["python3", ZONAS, out, zj, tmp], check=True, stdout=subprocess.DEVNULL)
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", tmp, "-c:v", "libx264", "-crf", "8", "-preset", "slow", "-pix_fmt", "yuv420p",
                        "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", out], check=True)
        os.remove(tmp); os.remove(zj)
        for x in os.listdir(od):
            if x.startswith(t["id"] + ".mp4.z"): os.remove(os.path.join(od, x))
    nf = subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0", "-show_entries", "stream=nb_read_frames",
                         "-of", "csv=p=0", out], capture_output=True, text=True).stdout.strip()
    print(f"{t['id']} {t['k']}@{t['ini']} vel={v} -> {nf}/{n} cuadros", flush=True)
