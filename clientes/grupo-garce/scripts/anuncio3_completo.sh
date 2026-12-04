set -e
S=/tmp/claude-0/-home-user-https-github-com-alesha-pro-tools/0949fc31-48f8-5558-be33-abcffc0b4ee5/scratchpad/rs; R=/home/user/https-github.com-alesha-pro-tools; cd $S
python3 trab/cortar.py trab/a3.json >/dev/null 2>&1
python3 - <<'E'
import json;C=json.load(open('cortes/anuncio3.mov.cortes.json'));o=0;U=[];sl=[]
for k,a,b in C['piezas']:
  for s in (50.12,50.50):
    if a<=s<=b: sl.append(round(o+s-a,2))
  o+=b-a;U.append(round(o,2))
json.dump(U[:-1],open('cortes/anuncio3.uniones.json','w'))
json.dump([{"t":sl[0],"x":0.37,"y":0.80,"semilla":1},{"t":sl[1],"x":0.37,"y":0.79,"semilla":2,"monedas":7,"billetes":3}],open('trab/a3_monedas.json','w'))
json.dump([{"t":sl[0],"archivo":"monedas_1","db":-9,"alinear":"pico"},{"t":sl[1],"archivo":"monedas_2","db":-9,"alinear":"inicio"}],open('trab/a3_sfx_extra.json','w'))
print('uniones',U[:-1],'golpes',sl,'dur',C['dur'])
E
python3 trab/monedas.py cortes/anuncio3.mov trab/a3_monedas.json cortes/anuncio3_fix.mov
python3 trab/trozos.py cortes/anuncio3_fix.mov trab/anuncio3_chk.json >/dev/null 2>&1
python3 -c "
import json;R=json.load(open('trab/anuncio3_chk.json'));W=[w for r in R for w in r['words']];json.dump(W,open('cortes/anuncio3.words.json','w'));print(' '.join(w[2] for w in W[-40:]))"
python3 trab/paginas2n.py cortes/anuncio3.words.json guion/anuncio3.txt guion/anuncio3.pages.json | tail -1
python3 $R/clientes/grupo-garce/scripts/voz_limpia.py cortes/anuncio3_fix.mov out/anuncio3_voz.wav
cd $R/.claude/skills/replicar-estilo/scripts
python3 aplicar.py $S/estilo_gg.json $S/cortes/anuncio3_fix.mov $S/out/anuncio3 --nombre gg_anuncio3 --palabras $S/cortes/anuncio3.words.json --paginas $S/guion/anuncio3.pages.json --uniones $S/cortes/anuncio3.uniones.json --musica $S/musica/bed_117.wav --musica-db -10 --voz $S/out/anuncio3_voz.wav --sfx-extra $S/trab/a3_sfx_extra.json --esquivar-cara > $S/out/a3_prep7.log 2>&1
python3 $R/clientes/grupo-garce/scripts/subir_claves.py $S/out/anuncio3/props.json $R/mi-reel/public/replica/gg_anuncio3/persona.webm > $S/out/a3_caras7.log
cd $R/mi-reel
npx remotion render src/index.ts Replica $S/out/anuncio3/gg_anuncio3_video.mp4 --props=$S/out/anuncio3/props.json --browser-executable=/opt/pw-browsers/chromium_headless_shell-1243/chrome-headless-shell-linux64/chrome-headless-shell --color-space=bt709 --image-format=png --crf=12 --x264-preset=slow --concurrency=2 > $S/out/a3_r7.log 2>&1
ffmpeg -y -v error -i $S/out/anuncio3/gg_anuncio3_video.mp4 -i $S/out/anuncio3/mezcla.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 256k -shortest -movflags +faststart $S/../entregables/anuncio3_v7.mp4
echo LISTO
