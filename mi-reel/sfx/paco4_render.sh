#!/bin/bash
# Paco 925 v4: uso  paco4_render.sh g1|g2|g3 <dir_trabajo> salida.mp4
# Requiere <dir>/props_<g>.json (paco4_specs.py). Música original (paco_musica.py), mezcla con ducking fuerte
# (paco_mezcla.py --duck 14), render mudo por trozos y mux.
set -u
G=$1; D=$2; OUTF=$3
R=/home/user/https-github.com-alesha-pro-tools/mi-reel
B=/opt/pw-browsers/chromium_headless_shell-1243/chrome-headless-shell-linux64/chrome-headless-shell
P=$D/props_$G.json; CHD=$D/chunks/$G; mkdir -p "$CHD"; cd "$R"
read DUR CORTE VOZ < <(python3 -c "import json;d=json.load(open('$P'));print(d['duration'],d['corte'],d['voz'])")
SEED=$(( $(echo $G | tr -dc 0-9) + 40 ))
[ -s "$D/mus_$G.wav" ] || python3 -I sfx/paco_musica.py "$D/mus_$G.wav" --dur "$DUR" --corte "$CORTE" --seed $SEED --bpm 84
python3 -I sfx/paco_mezcla.py "$P" "public/$VOZ" "$D/mus_$G.wav" "$D/mix_$G.wav" --musica-db -5 --duck 14
N=$(python3 -c "import math;print(math.ceil($DUR*30))")
CH=${CH:-300}; : > "$CHD/list.txt"
for ((s=0; s<N; s+=CH)); do e=$((s+CH-1)); ((e>=N)) && e=$((N-1)); f="$CHD/c_$s.mp4"
  for try in 1 2 3; do [ -s "$f" ] && break
    npx remotion render src/index.ts PacoPlata4 "$f" --props="$P" --frames=$s-$e --codec=h264 --crf=16 --color-space=bt709 --concurrency=2 --muted --browser-executable=$B --log=error 2>&1 | tail -3
  done
  [ -s "$f" ] || { echo "FALLÓ trozo $s"; exit 1; }
  echo "file '$f'" >> "$CHD/list.txt"
done
ffmpeg -nostdin -v error -y -f concat -safe 0 -i "$CHD/list.txt" -i "$D/mix_$G.wav" -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -ar 48000 -shortest -movflags +faststart "$OUTF"
echo LISTO "$OUTF"
