#!/bin/bash
# uso: render.sh g1_fem salida.mp4   (render mudo por trozos + mezcla de paco_mezcla.py)
set -u
ID=$1; OUTF=$2
R=/home/user/https-github.com-alesha-pro-tools/mi-reel
SP=/tmp/claude-0/-home-user-https-github-com-alesha-pro-tools/0949fc31-48f8-5558-be33-abcffc0b4ee5/scratchpad/paco3
B=/opt/pw-browsers/chromium_headless_shell-1243/chrome-headless-shell-linux64/chrome-headless-shell
P=$SP/props/$ID.json; CHD=$SP/chunks/$ID; mkdir -p "$CHD"; cd "$R"
N=$(python3 -c "import json,math;print(math.ceil(json.load(open('$P'))['duration']*30))")
CH=${CH:-150}; : > "$CHD/list.txt"
for ((s=0; s<N; s+=CH)); do e=$((s+CH-1)); ((e>=N)) && e=$((N-1)); f="$CHD/c_$s.mp4"
  for try in 1 2 3; do [ -s "$f" ] && break
    npx remotion render src/index.ts PacoPlata3 "$f" --props="$P" --frames=$s-$e --codec=h264 --crf=16 --color-space=bt709 --concurrency=2 --muted --browser-executable=$B --log=error 2>&1 | tail -3
  done
  [ -s "$f" ] || { echo "FALLÓ trozo $s"; exit 1; }
  echo "file '$f'" >> "$CHD/list.txt"
done
ffmpeg -nostdin -v error -y -f concat -safe 0 -i "$CHD/list.txt" -i "$SP/mus/mix_$ID.wav" -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -ar 48000 -shortest -movflags +faststart "$OUTF"
echo LISTO "$OUTF"
