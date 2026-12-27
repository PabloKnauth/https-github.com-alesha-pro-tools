#!/bin/bash
# Paco 925 v5: tomas Figaro ya renderizadas (paco_blender3.py --figaro) → codificar, recortes, música/mezcla y render de los 3 videos.
#   paco5_post.sh <dir_trabajo>   (espera <dir>/3d/<toma>/0059.jpg; props en <dir>/props/g1..3.json; salida <dir>/out/)
set -u
D=$1; R=/home/user/https-github.com-alesha-pro-tools/mi-reel; OUT=$R/public/paco5/media; mkdir -p $OUT "$D/out" "$D/mus"
B=/opt/pw-browsers/chromium_headless_shell-1243/chrome-headless-shell-linux64/chrome-headless-shell
MI="minterpolate=fps=30:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1"
for d in "$D"/3d/*/; do n=$(basename "$d"); [ -s "$d/0059.jpg" ] || continue; [ -s "$OUT/$n.mp4" ] && continue
  if [ -s "$d/mask/0059.png" ]; then
    ffmpeg -nostdin -v error -y -framerate 15 -i "$d/%04d.jpg" -framerate 15 -i "$d/mask/%04d.png" -filter_complex \
      "[1]alphaextract,format=gray,format=yuv420p[m];[0]format=yuv420p[c];[c][m]hstack,$MI,split[s1][s2];[s1]crop=iw/2:ih:0:0,scale=1080:1920:flags=lanczos,unsharp=5:5:0.5,split[bg][bg2];[s2]crop=iw/2:ih:iw/2:0,scale=1080:1920:flags=lanczos,format=gray[mm];[bg2][mm]alphamerge,format=yuva420p[fg]" \
      -map "[bg]" -c:v libx264 -crf 15 -preset medium -pix_fmt yuv420p -color_primaries bt709 -color_trc bt709 -colorspace bt709 "$OUT/$n.mp4" \
      -map "[fg]" -c:v libvpx-vp9 -pix_fmt yuva420p -b:v 0 -crf 22 -row-mt 1 -auto-alt-ref 0 "$OUT/${n}_fg.webm" && echo "codificada $n (+fg)"
  else
    ffmpeg -nostdin -v error -y -framerate 15 -i "$d/%04d.jpg" -vf "$MI,scale=1080:1920:flags=lanczos,unsharp=5:5:0.5" \
      -c:v libx264 -crf 15 -preset medium -pix_fmt yuv420p -color_primaries bt709 -color_trc bt709 -colorspace bt709 "$OUT/$n.mp4" && echo "codificada $n"
  fi
done
# recortes de la cadena (fotograma + máscara de la toma)
rc() { python3 -I - "$1" "$2" "$3" <<'PY'
import sys
from PIL import Image
img, mask, out = sys.argv[1:4]
a = Image.open(img).convert("RGB"); m = Image.open(mask)
al = (m.split()[-1] if m.mode == "RGBA" else m.convert("L")).resize(a.size)
r = a.copy(); r.putalpha(al); r = r.crop(al.point(lambda v: 255 if v > 20 else 0).getbbox())
w, h = r.size; s = max(w, h) + 40; c = Image.new("RGBA", (s, s)); c.paste(r, ((s - w) // 2, (s - h) // 2)); c.save(out)
PY
}
[ -s $OUT/C_figaro_limpia.png ] || rc "$D/3d/F3_clara/0030.jpg" "$D/3d/F3_clara/mask/0030.png" $OUT/C_figaro_limpia.png
[ -s $OUT/C_figaro_negra.png ] || rc "$D/3d/F1_negra/0030.jpg" "$D/3d/F1_negra/mask/0030.png" $OUT/C_figaro_negra.png
cd $R
for g in g1 g2 g3; do
  [ -s "$D/out/Paco925_v5_$(case $g in g1) echo 1_oxidacion;; g2) echo 2_conservar_brillo;; g3) echo 3_que_significa_925;; esac).mp4" ] && continue
  P=$D/props/$g.json
  read DUR CORTE VOZ < <(python3 -c "import json;d=json.load(open('$P'));c=[i for i in d['items'] if i['type']=='cierre'][0];print(d['duration'],c['at'],d['voz'])")
  [ -s "$D/mus/$g.wav" ] || python3 -I sfx/paco_musica.py "$D/mus/$g.wav" --dur "$DUR" --corte "$CORTE" --seed $(( ${g#g} + 6 ))
  python3 -I sfx/paco_mezcla.py "$P" "public/$VOZ" "$D/mus/$g.wav" "$D/mus/mix_$g.wav" --musica-db -5 --duck 14
  N=$(python3 -c "import math;print(math.ceil($DUR*30))"); CHD=$D/chunks/$g; mkdir -p $CHD; : > "$CHD/list.txt"
  for ((s=0; s<N; s+=150)); do e=$((s+149)); ((e>=N)) && e=$((N-1)); f="$CHD/c_$s.mp4"
    for try in 1 2 3; do [ -s "$f" ] && break
      npx remotion render src/index.ts PacoPlata3 "$f" --props="$P" --frames=$s-$e --codec=h264 --crf=16 --color-space=bt709 --concurrency=2 --muted --browser-executable=$B --log=error 2>&1 | tail -3
    done
    [ -s "$f" ] || { echo "FALLÓ $g trozo $s"; exit 1; }
    echo "file '$f'" >> "$CHD/list.txt"
  done
  case $g in g1) NM=1_oxidacion;; g2) NM=2_conservar_brillo;; g3) NM=3_que_significa_925;; esac
  ffmpeg -nostdin -v error -y -f concat -safe 0 -i "$CHD/list.txt" -i "$D/mus/mix_$g.wav" -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -ar 48000 -shortest -movflags +faststart "$D/out/Paco925_v5_$NM.mp4"
  [ -s "$D/out/Paco925_v5_$NM.mp4" ] && rm -rf "${CHD:?}"   # libera disco (cuota de la sesión)
  find /tmp -maxdepth 1 -name 'remotion-*' -mmin +1 -exec rm -rf {} + 2>/dev/null
  echo "LISTO $g $(date +%T)"
done
echo POST_FIN
