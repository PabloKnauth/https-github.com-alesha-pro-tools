#!/bin/bash
# Render de Replica por trozos de 200 cuadros con reintentos (el render de una sola vez se caía en el cuadro ~350 con
# "Failed to fetch …/proxy", dic 2026) + mezcla. Uso: render_trozos.sh <S> <N> [public_dir]
set -u
S=$1; N=$2; PUB=${3:-}; R=/home/user/https-github.com-alesha-pro-tools
B=/opt/pw-browsers/chromium_headless_shell-1243/chrome-headless-shell-linux64/chrome-headless-shell
P=$S/out/$N/props.json; C=$S/out/$N/trozos; mkdir -p "$C"; cd $R/mi-reel
PD=""; if [ -n "$PUB" ]; then rm -rf "${PUB:?}/replica/yh_$N"; cp -al $R/mi-reel/public/replica/yh_$N "$PUB/replica/"; PD="--public-dir=$PUB"; fi
NF=$(python3 -c "import json,math;print(math.ceil(json.load(open('$P'))['duration']*30))"); : > "$C/list.txt"
for ((s=0; s<NF; s+=200)); do e=$((s+199)); ((e>=NF)) && e=$((NF-1)); f="$C/c_$s.mp4"
  for try in 1 2 3; do [ -s "$f" ] && break
    npx remotion render src/index.ts Replica "$f" --props="$P" $PD --frames=$s-$e --browser-executable=$B --color-space=bt709 \
      --image-format=png --crf=12 --x264-preset=slow --concurrency=2 --muted --log=error 2>&1 | tail -2
  done
  [ -s "$f" ] || { echo "FALLÓ trozo $s"; exit 1; }
  echo "file '$f'" >> "$C/list.txt"
done
ffmpeg -nostdin -y -v error -f concat -safe 0 -i "$C/list.txt" -i $S/out/$N/mezcla.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 256k \
  -shortest -movflags +faststart $S/out/$N/${N}_vF.mp4 && rm -rf "${C:?}" && echo "LISTO $S/out/$N/${N}_vF.mp4"
