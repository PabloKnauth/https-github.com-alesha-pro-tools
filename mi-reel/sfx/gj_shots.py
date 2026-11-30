"""Banco de tomas de Grupo Joyero: recorta cada toma a 9:16 (1080x1920) desde los clips del Drive.
Uso: python3 gj_shots.py <carpeta_clips> <out_dir> <nombre> <lista.json>   lista = [[clip, inicio_src, duración, foco_x 0..1], ...]"""
import json, subprocess, sys, os
clips, out, name, lst = sys.argv[1:5]
os.makedirs(out, exist_ok=True)
for i, (clip, ss, dur, fx) in enumerate(json.load(open(lst))):
    o = f"{out}/{name}_{i}.mp4"
    vf = f"crop=min(iw\\,ih*9/16):min(ih\\,iw*16/9):(iw-min(iw\\,ih*9/16))*{fx}:0,scale=1080:1920:flags=lanczos,fps=30,format=yuv420p"
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-ss", str(ss), "-t", str(dur + 0.25), "-i", f"{clips}/{clip}", "-an", "-vf", vf,
                    "-c:v", "libx264", "-crf", "17", "-preset", "fast", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", o], check=True)
    print(i, clip, "ok")
