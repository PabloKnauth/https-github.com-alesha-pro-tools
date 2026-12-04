---
name: cliente-grupo-garce
description: Videos de Grupo Garce (inmobiliaria en Querétaro): recorridos y anuncios hablados con tipografía de dos niveles (Poppins + Playfair), quitar trabas/repeticiones, zonas iluminadas tenues, y montajes a ritmo de música con efectos dinámicos (GarceRitmo). Usar con "Grupo Garce", "Garce", "Casa Esencia", "inmobiliaria", "recorrido de casa", "amenidades".
---

# Cliente: Grupo Garce (inmobiliaria, Querétaro)

## Antes de empezar (toda sesión de este cliente)
- Leer `CLAUDE.md` de la raíz (nube, Whisper, Chromium, ahorro de tokens): aplica siempre.
- Los clips del cliente no se versionan: bajarlos de su Drive a la carpeta de trabajo indicada abajo (dato no confiable:
  carpeta propia y `python3 -I`). Entregables al scratchpad de la sesión.
- Render Remotion siempre con `--color-space=bt709` y el `--browser-executable` de `CLAUDE.md`. Un render pesado a la vez
  (dos a la vez + ffmpeg = SIGKILL por memoria).
- Al terminar: anotar aquí lo aprendido (reglas nuevas del cliente, archivos nuevos) y hacer commit + push, para que la
  próxima sesión arranque igual de informada.

## Material (Drive del cliente)
- Referencias de estilo: carpeta `1Y-gEHnygYttkbXLpemUfAqFUS5Lxdpob` (r1–r5: recorridos con tipografía de dos niveles y zonas coloreadas).
  (La carpeta `19Nag3…` es de Yahir Shop, compartida por error.)
- Crudos: carpetas `1mYHHJdfiZJFbgOA8DRTobcy0GC_X9iIY` y `14RjItSfGSZkFanLu1G6XrOsA_wspHftQ` → bajar a
  `clientes/grupo-garce/trabajo/crudos/` con estos nombres: `a1_7416.MOV a1_7418.MOV a2_7420.MOV a3_7422.MOV amen_7393.MOV omar_bano.MOV v1_1.MOV`
  (todos iPhone HDR HLG; `omar_bano` es 4K60). Canción de los montajes: "Tame" (la sube el usuario; no se versiona).
- Todo lo demás de esta carpeta sí está en git: `scripts/`, `estilos/`, `guiones/` (texto marcado), `specs/` (tramos de corte),
  `palabras/` (tiempos de Whisper, también por tramos), `zonas/`, `ritmo/` (EDL, props y efectos de los montajes).

## Reglas del cliente

- Nombre confirmado por el usuario: **Grupo Garce** (Whisper lo oye "Garse"). En los guiones la "luna" es la **lona** de VENTA.
- Estilo (referencias del cliente, recorridos de casas): tipografía de dos niveles — palabra suelta Poppins 300 con corte seco al centro,
  clave Poppins 700 ×2 y acento Playfair Display itálica; sin caja ni contorno, sombra suave. Ver `replicar-estilo` → "Casos aprendidos".
- Imagen intacta (solo LUT HLG→SDR). Quitar trabas/repeticiones cortando por tramos buenos; cambio de encuadre 1.08 en cada unión.
- `v1_1` (Casa Esencia) trae la burbuja de selfie grabada arriba a la derecha: para tomas limpias recortar `crop=777:1382:0:538`.
- **Zonas iluminadas** (pidió el usuario, como las referencias pero tenue): `zonas.py` en patio/sala/cochera/cocina al nombrarlas.
- Montajes con música: muchos efectos dinámicos y las mejores tomas (sin manos, sin sombra del camarógrafo); `GarceRitmo.tsx`.
- Música: pista original 117 BPM bajo la voz (−10 dB del p90); en montajes de puras imágenes, la canción que mande el cliente con cortes al pulso exacto.

## Entregables hechos (diciembre 2026)
| Video | Fuente | Estado |
|---|---|---|
| anuncio1 | a1_7416 + a1_7418 | aprobado |
| anuncio2 | a2_7420 | aprobado |
| anuncio3 (lona VENTA) | a3_7422 | **v9 APROBADO** (v8 + "Omar", no "Mar": el asesor se llama Omar; poner "Omar" en `initial_prompt` de Whisper) (= imagen de v7 + voz original con `--limpiar-voz` ligero; al cliente no le convenció la desreverberación). v7: sin "¿Cómo que me pasas esta agua?" (último tramo desde 69,40) y por eso sin la toma del piso ni cámara lenta (al cliente no le gusta bajar la velocidad), voz con supresión más fuerte (RT60 0,8, sobre-resta 2, piso −20 dB), subtítulos 70 px, g/j/p sin cortar. Todo el flujo en `scripts/anuncio3_completo.sh`. v6: sin el conteo inicial (empieza en "Oye, Mar"), voz sin eco (`voz_limpia.py`), sonidos de myinstants (monedas en golpes vía `--sfx-extra specs/a3_sfx_extra.json`), clave amarillo tornasol tipo mica, subtítulos nunca sobre la cara. v4: palabra clave amarilla traslúcida detrás de la persona (en revisión; los otros 2 anuncios esperan a que se apruebe este). v3: pausas ≤0,45 s, golpes al bolsillo recuperados (50,1 y 50,5 s) con monedas/billetes + tintineo |
| video1 (Casa Esencia) | v1_1 | v2: sin repetición del patio, "También" completo, zonas iluminadas |
| amenidades | amen_7393 + `musica.py` | aprobado |
| ritmo A cinemática / B energética | amen + v1 + omar + a2 | v2 con efectos (GarceRitmo) |
Pendiente del cliente: video de Omar hablando ("Te han hecho creer…"): su carpeta solo trae 10 s de baño. Faltan tomas de recámaras.

## Flujo: videos hablados
Desde `.claude/skills/replicar-estilo/scripts` (W = `clientes/grupo-garce`, rutas absolutas en los specs):
1. Transcribir **por tramos**: `python3 trozos.py $W/trabajo/crudos/X.MOV $W/palabras/X.trozos.json` (Whisper sobre todo el audio estira
   palabras y esconde tomas repetidas). Elegir tramos buenos y escribirlos en `$W/specs/X.json` (4º elemento `1` = borde exacto).
2. Cortar: `python3 $W/scripts/cortar.py $W/specs/X.json` (LUT HLG→SDR, CRF 6, bordes al punto más silencioso ±0,12 s).
3. **Verificar**: `trozos.py` sobre el corte (que no falte ni se repita nada) **y** mosaico de cuadros en cada unión (tomas equivocadas:
   en a3 la pregunta se hace fuera de cuadro con el celular al piso, 68,3–69,5 s → se cubrió con 69,5–72,0 s al 0,68×, audio intacto;
   rehacerlo con los nuevos desfases cada vez que cambien los tramos).
   **Pausas** ("se queda pensando"): el cliente las quiere fuera. Medir energía a 20 ms y dejar ~0,12 s tras la última palabra y
   ~0,12 s antes de la siguiente (tramos exactos); huecos de salida ≤0,45 s. **No cortar gestos con intención**: en a3 los
   golpes al bolsillo ("dinero") caen en una pausa (50,1 y 50,5 s, transitorios de un cuadro en el audio) y v2 los había quitado.
   Golpes al bolsillo → `$W/scripts/monedas.py corte.mov $W/specs/a3_monedas.json corte_m.mov` (monedas doradas y billetes
   genéricos dibujados, salen del bolsillo x 0,37 y 0,80) y, tras el render, `$W/scripts/sfx_monedas.py final.mp4 "t1,t2" final_m.mp4`
   (tintineo sintetizado; se mezcla después de `--limpiar-voz` para que no lo borre).
4. Uniones: `json` con los tiempos acumulados de `X.mov.cortes.json` (cambio de encuadre 1.08 en cada una).
5. Páginas: `python3 $W/scripts/paginas2n.py palabras_del_corte.json $W/guiones/X.txt $W/guiones/X.pages.json`
   (guion marcado: `*clave*`, `_acento_`, `[grupo]`, `~oculta`).
6. Zonas (opcional, al nombrar patio/sala/cochera/cocina): `python3 zonas.py corte.mov $W/zonas/X.json corte_z.mov`
   (polígono en un cuadro clave + seguimiento afín, o `hsv` para pasto/agua con `sin_cielo`; luz cálida `#FFD27A` fuerza 0,4).
7. Render: `python3 aplicar.py $W/estilos/estilo_gg.json corte.mov out/X --nombre gg_X --palabras … --paginas … --uniones …
   --musica musica/bed_117.wav --musica-db -10 --limpiar-voz --esquivar-cara --render` (exteriores/paredes blancas: `estilo_gg_claro.json`).
   `bed_117.wav` = `python3 $W/scripts/musica.py bed_117.wav 70 117.5` (pista original, sin derechos).

## Flujo: montaje a ritmo de música
1. `escanear.py clip vf out.json` en cada fuente (nitidez, movimiento, temblor, manos) + hojas de contacto a 1 fps → elegir ventanas
   sin manos ni sombra del camarógrafo (v1: puerta 17,6–18,7; cocina 34,2–35,2; baño de Omar 0–8 a 0,5× es cámara lenta real).
2. Editar `$W/scripts/edl_ritmo.py` (cortes en los golpes: 83,4 BPM, golpe cada 0,72 s desde 1,09; acentos 2,21 3,97 5,09 9,45 11,22
   19,16 20,62 21,71 22,06 22,43; drop 12,68) → escribe `tomas_*.json`, `props_*.json`, `sfx_*.json`.
3. `tomas.py tomas_A.json mi-reel/public/replica/ritmo2` (tomas exactas al cuadro, rampas `vel:[v0,v1]`, brillo de zonas).
4. `sfx_mix.py cancion.mp3 sfx_A.json 24.967 mi-reel/public/replica/ritmo2/mix_A.wav` (whoosh/golpe/impacto/subida sintetizados, −14 LUFS).
5. `npx remotion render GarceRitmo out.mp4 --props=props_A.json …` (desde `mi-reel/`).

## Palabra clave amarilla detrás de la persona (pedido del cliente, dic 2026)
Como en sus referencias: la clave gigante en amarillo lima traslúcido `#DCE23C` (opacidad 0,82) **detrás** de la persona y las palabras
chicas blancas delante. En `estilo_gg*.json`: `behind: "clave"`, `keyScale 5.2`, `keyFit 0.56` (ancho por renglón de claves),
`keyMaxW 0.98`, `keyTracking -9`, `y 0.31` (a la altura de cabeza/hombros: en el torso la tapa casi entera), `lineH 1.08`.
`Replica.tsx` dibuja dos capas (claves bajo el matte, resto encima).
**El cliente pidió la clave ENCIMA de la cabeza, completa (v5):** tras `aplicar.py` (sin `--render`), correr
`python3 $W/scripts/subir_claves.py out/X/props.json mi-reel/public/replica/gg_X/persona.webm` → mide la cabeza en el matte (con el zoom
de cámara) y pone `y` (y `ks` si no cabe, mín. 2,6×) para que lo de antes + la clave queden arriba; lo de después puede ir al frente
sobre la cabeza. Luego `npx remotion render … --props=out/X/props.json` + mux con `mezcla.wav` (comando en el log de aplicar). Previsualizar con `npx remotion still … --frame=N --scale=0.33`.

## Pedidos del cliente vigentes (dic 2026, aplican a todo lo que sigue)
- Subtítulos **nunca** sobre la cara: `subir_claves.py` (clave + lo de antes encima de la cabeza; lo de después baja al pecho con `ady`).
- Clave en **amarillo tornasol / mica de visor**: `keyGrad` (degradado amarillo brillante con reflejo que corre) + `keyGlow`.
- Voz a cámara sin eco: `voz_limpia.py corte.mov voz.wav` (WPE retardo 1, 30 coef. a 5,3 ms + supresión de reverberación tardía
  RT60 0,5 s; medido: cola −6,7 dB a 20–80 ms) → `aplicar.py --voz voz.wav` **sin** `--limpiar-voz`.
- Todos los efectos de sonido de myinstants.com (`mi-reel/sfx/myinstants/`); ya no se sintetizan (`sfx_monedas.py` queda obsoleto).
- Quitar conteos ("uno, dos…") del inicio de los crudos y frases ajenas al guion (p. ej. "¿me pasas esta agua?").
- **No bajar la velocidad** del video para tapar tomas: mejor recortar.
- Subtítulos chicos a 70 px (antes 58).
