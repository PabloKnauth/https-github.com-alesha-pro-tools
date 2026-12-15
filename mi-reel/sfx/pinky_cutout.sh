#!/bin/bash
# Persona recortada sin halo de la pared: erosiona 3 px la máscara de matte.py y suaviza el borde.
# Uso: pinky_cutout.sh matte.webm cutout.webm
ffmpeg -nostdin -v error -y -c:v libvpx-vp9 -i "$1" -filter_complex \
  "[0]format=yuva420p,split[c][a];[a]alphaextract,erosion,erosion,erosion,gblur=sigma=1.4[m];[c][m]alphamerge,format=yuva420p" \
  -c:v libvpx-vp9 -pix_fmt yuva420p -b:v 0 -crf 20 -row-mt 1 -deadline good -cpu-used 4 -auto-alt-ref 0 "$2"
