#!/bin/bash
# Flujo completo y aprobado (anuncio3 v9) para un video hablado de Grupo Garce.
# Uso: bash anuncio_completo.sh <S=carpeta de trabajo> <nombre, p. ej. anuncio1> <spec.json> [estilo=estilo_gg.json] [sfx_extra.json]
# En S: crudos/, guion/<nombre>.txt, musica/bed_117.wav, estilos. Salida: S/out/<nombre>/<nombre>_vF.mp4 (voz original ligera).
# Para cambiar solo la voz después: voz_limpia.py + remezclar.py (no hace falta re-renderizar).
set -e
S=$1; N=$2; SPEC=$3; EST=${4:-$S/estilo_gg.json}; EXTRA=$5
R=/home/user/https-github.com-alesha-pro-tools; G=$R/clientes/grupo-garce/scripts; RS=$R/.claude/skills/replicar-estilo/scripts
cd $S
python3 $G/cortar.py $SPEC >/dev/null 2>&1
for i in 1 2; do  # pausas > 0,45 s: recortarlas en el spec y volver a cortar
  python3 $G/trozos.py cortes/$N.mov trab/${N}_chk.json 0.3 >/dev/null 2>&1
  [ "$(python3 $G/recortar_huecos.py $SPEC cortes/$N.mov.cortes.json trab/${N}_chk.json)" = 0 ] && break
  python3 $G/cortar.py $SPEC >/dev/null 2>&1
done
python3 - "$S/cortes/$N.mov.cortes.json" "$S/cortes/$N.uniones.json" <<'E'
import json,sys;C=json.load(open(sys.argv[1]));o=0;U=[]
for k,a,b in C['piezas']:
  o+=b-a
  if not U or o-U[-1]>=1.5: U.append(round(o,2))  # recortes de pausas seguidos: un solo cambio de encuadre cada 1,5 s
U=[u for u in U if u<C['dur']-0.05];json.dump(U,open(sys.argv[2],'w'));print('uniones',U,'dur',round(C['dur'],2))
E
python3 $G/trozos.py cortes/$N.mov trab/${N}_chk.json 0.3 >/dev/null 2>&1
python3 -c "
import json;R=json.load(open('trab/${N}_chk.json'));W=[w for r in R for w in r['words']];json.dump(W,open('cortes/$N.words.json','w'))
print('inicio',R[0]['t0'],'| huecos >0.45:',[(round(a['t1'],2),round(b['t0']-a['t1'],2)) for a,b in zip(R,R[1:]) if b['t0']-a['t1']>0.45])"
python3 $G/paginas2n.py cortes/$N.words.json guion/$N.txt guion/$N.pages.json | tail -1
X=""; [ -n "$EXTRA" ] && X="--sfx-extra $EXTRA"
cd $RS && python3 aplicar.py $EST $S/cortes/$N.mov $S/out/$N --nombre gg_$N --palabras $S/cortes/$N.words.json --paginas $S/guion/$N.pages.json \
  --uniones $S/cortes/$N.uniones.json --musica $S/musica/${MUSICA:-bed_117.wav} --musica-db -10 --limpiar-voz $([ -n "$SIN_CARA" ] || echo --esquivar-cara) $X > $S/out/${N}_prep.log 2>&1
[ -n "$SIN_SUBIR" ] || python3 $G/subir_claves.py $S/out/$N/props.json $R/mi-reel/public/replica/gg_$N/persona.webm > $S/out/${N}_caras.log
[ -n "$POST" ] && python3 $G/fusion_caras.py $S/out/$N/props.json $S/cortes/$N.mov.cortes.json $POST
cd $R/mi-reel && npx remotion render src/index.ts Replica $S/out/$N/gg_${N}_video.mp4 --props=$S/out/$N/props.json \
  --browser-executable=/opt/pw-browsers/chromium_headless_shell-1243/chrome-headless-shell-linux64/chrome-headless-shell \
  --color-space=bt709 --image-format=png --crf=12 --x264-preset=slow --concurrency=2 > $S/out/${N}_render.log 2>&1
ffmpeg -y -v error -i $S/out/$N/gg_${N}_video.mp4 -i $S/out/$N/mezcla.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 256k -shortest \
  -movflags +faststart $S/out/$N/${N}_vF.mp4
echo "LISTO $S/out/$N/${N}_vF.mp4"
