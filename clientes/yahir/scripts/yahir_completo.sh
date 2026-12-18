#!/bin/bash
# Video hablado de Yahir a partir de varias tomas (estilo "claves" del video 2 v3 + extras por video).
# Uso: bash yahir_completo.sh <S=carpeta de trabajo> <nombre> <spec.json> [post.py]
# En S: guion/<nombre>.txt. SIN_CORTAR=1 usa el corte ya hecho; SIN_RECORTE=1 no recorta pausas solo (tramos a mano). Usa el flujo de cortes de Grupo Garce (cortar.py con LUT, recorte de pausas, uniones),
# la voz con yahir_voice.py, sin música, caras con --haar y un post opcional (memes/tabla) que edita props.json y
# escribe S/trab/<nombre>_sfx.json (efectos a mano). Salida: S/out/<nombre>/<nombre>_vF.mp4
set -e
S=$1; N=$2; SPEC=$3; POSTPY=$4
R=/home/user/https-github.com-alesha-pro-tools; G=$R/clientes/grupo-garce/scripts; RS=$R/.claude/skills/replicar-estilo/scripts
EST=$R/clientes/yahir/estilos/estilo_yahir_claves.json
cd $S; mkdir -p trab out cortes
[ -n "$SIN_CORTAR" ] || python3 $G/cortar.py $SPEC >/dev/null 2>&1
[ -n "$SIN_RECORTE" ] || for i in 1 2; do  # pausas > 0,4 s, dejando 0,1 s por lado. Más fino (0,2) cortó palabras: su voz baja parece silencio
  python3 $G/trozos.py cortes/$N.mov trab/${N}_chk.json 0.3 >/dev/null 2>&1
  [ "$(python3 $G/recortar_huecos.py $SPEC cortes/$N.mov.cortes.json trab/${N}_chk.json 0.4 0.2)" = 0 ] && break
  python3 $G/cortar.py $SPEC >/dev/null 2>&1
done
python3 - "$S/cortes/$N.mov.cortes.json" "$S/cortes/$N.uniones.json" <<'E'
import json,sys;C=json.load(open(sys.argv[1]));o=0;U=[]
for k,a,b,*_ in C['piezas']:
  o+=b-a
  if not U or o-U[-1]>=1.2: U.append(round(o,2))
U=[u for u in U if u<C['dur']-0.05];json.dump(U,open(sys.argv[2],'w'));print('uniones',U,'dur',round(C['dur'],2))
E
[ -n "$SIN_CORTAR" ] && [ -s cortes/$N.words.json ] || python3 $R/clientes/yahir/scripts/transcribir_yahir.py cortes/$N.mov cortes/$N.words.json "$WHISPER_EXTRA"
python3 $G/paginas2n.py cortes/$N.words.json guion/$N.txt guion/$N.pages.json | tail -1
ffmpeg -y -v error -i cortes/$N.mov -vn -ac 1 -ar 48000 trab/${N}_voz_in.wav
# ruido de fondo fuera (pedido del usuario, dic 2026): voz separada con MDX-Net antes de la limpieza; SIN_SEPARAR=1 lo salta
[ -n "$SIN_SEPARAR" ] || { python3 $R/clientes/yahir/scripts/separar_voz.py trab/${N}_voz_in.wav trab/${N}_voz_sep.wav && mv trab/${N}_voz_sep.wav trab/${N}_voz_in.wav; }
python3 $R/mi-reel/sfx/yahir_voice.py trab/${N}_voz_in.wav cortes/$N.words.json trab/${N}_voz.wav > out/${N}_voz.log 2>&1
X=""; if [ -n "$POSTPY" ]; then python3 $POSTPY cortes/$N.words.json trab/${N}_sfx.json; X="--sfx-extra $S/trab/${N}_sfx.json"; fi
cd $RS && python3 aplicar.py $EST $S/cortes/$N.mov $S/out/$N --nombre yh_$N --palabras $S/cortes/$N.words.json --paginas $S/guion/$N.pages.json \
  --uniones $S/cortes/$N.uniones.json --voz $S/trab/${N}_voz.wav --esquivar-cara $X > $S/out/${N}_prep.log 2>&1
python3 $G/subir_claves.py $S/out/$N/props.json $R/mi-reel/public/replica/yh_$N/persona.webm --ancho-max --haar $S/cortes/$N.mov > $S/out/${N}_caras.log
[ -n "$POSTPY" ] && python3 $POSTPY $S/cortes/$N.words.json --props $S/out/$N/props.json
[ -n "$SIN_RENDER" ] && { echo "PREPARADO $S/out/$N/props.json"; exit 0; }  # render aparte (p. ej. por trozos: render_trozos.sh)
while pgrep -f "remotion render|cola7.sh" >/dev/null; do sleep 20; done  # un render pesado a la vez
# PUBLIC_DIR=<carpeta>: render con una public mínima (Remotion copia public/ entera en cada render; con 7 GB de replica/ llenó el disco)
PD=""; if [ -n "$PUBLIC_DIR" ]; then rm -rf "${PUBLIC_DIR:?}/replica/yh_$N"; cp -al $R/mi-reel/public/replica/yh_$N "$PUBLIC_DIR/replica/"; PD="--public-dir=$PUBLIC_DIR"; fi
cd $R/mi-reel && npx remotion render src/index.ts Replica $S/out/$N/yh_${N}_video.mp4 --props=$S/out/$N/props.json $PD \
  --browser-executable=/opt/pw-browsers/chromium_headless_shell-1243/chrome-headless-shell-linux64/chrome-headless-shell \
  --color-space=bt709 --image-format=png --crf=12 --x264-preset=slow --concurrency=2 > $S/out/${N}_render.log 2>&1
ffmpeg -y -v error -i $S/out/$N/yh_${N}_video.mp4 -i $S/out/$N/mezcla.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 256k -shortest \
  -movflags +faststart $S/out/$N/${N}_vF.mp4
echo "LISTO $S/out/$N/${N}_vF.mp4"
