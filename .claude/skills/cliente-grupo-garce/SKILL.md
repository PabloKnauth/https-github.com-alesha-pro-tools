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
- Crudos: carpetas `1mYHHJdfiZJFbgOA8DRTobcy0GC_X9iIY` y `14RjItSfGSZkFanLu1G6XrOsA_wspHftQ` (revisar SIEMPRE con `'<id>' in ancestors` **y seguir `nextPageToken` hasta el final** — `search_files` devuelve 1 archivo + token aunque pidas 100; así se perdieron 8 de 9 tomas del POV y las tomas 2–4 de "Video 1": la subcarpeta "Video POV - Omar" se pasó por alto al listar solo hijos directos) → bajar a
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
| anuncio1 | a1_7416 + a1_7418 | v2 con el estilo final: quitada la toma repetida "Y en Grupo Garce le vamos a ayudar." (a1_7418 6,48–8,5; queda la completa), pausas recortadas; en revisión |
| anuncio2 | a2_7420 | v2 con el estilo final (arranque 0,64 s recortado); en revisión |
| anuncio3 (lona VENTA) | a3_7422 | **v9 APROBADO** (v8 + "Omar", no "Mar": el asesor se llama Omar; poner "Omar" en `initial_prompt` de Whisper) (= imagen de v7 + voz original con `--limpiar-voz` ligero; al cliente no le convenció la desreverberación). v7: sin "¿Cómo que me pasas esta agua?" (último tramo desde 69,40) y por eso sin la toma del piso ni cámara lenta (al cliente no le gusta bajar la velocidad), voz con supresión más fuerte (RT60 0,8, sobre-resta 2, piso −20 dB), subtítulos 70 px, g/j/p sin cortar. Todo el flujo en `scripts/anuncio3_completo.sh`. v6: sin el conteo inicial (empieza en "Oye, Mar"), voz sin eco (`voz_limpia.py`), sonidos de myinstants (monedas en golpes vía `--sfx-extra specs/a3_sfx_extra.json`), clave amarillo tornasol tipo mica, subtítulos nunca sobre la cara. v4: palabra clave amarilla traslúcida detrás de la persona (en revisión; los otros 2 anuncios esperan a que se apruebe este). v3: pausas ≤0,45 s, golpes al bolsillo recuperados (50,1 y 50,5 s) con monedas/billetes + tintineo |
| video1 (Casa Esencia) | v1_1 | v2 (dic 2026): pausas >0,5 s recortadas (58 s), estilo nuevo con claves al frente bajo el recuadro selfie; spec `specs/v1.json` + `specs/v1_zonas.json` |
| amenidades | amen_7393 + `musica.py` (`aplicar.py --voz musica/amen_bed.wav`) | v2 (dic 2026): claves amarillo tornasol al frente, myinstants |
| ritmo A cinemática / B energética | amen + v1 + omar + a2 | v3 (dic 2026): claves de los títulos en amarillo tornasol (como los hablados); A con audio arreglado (abajo) |
| POV Omar (recorrido) | 9 tomas `pov_3440…3466` (carpeta `1fH1v_dt1K9n5ae0q7fCokZknqoQqZw33`; 3449 y 3452 son stock sin voz) | v2 (dic 2026, 45,7 s): orden fachada→entrada→comedor→cocina→domo→recámaras→CTA; stock como `insertos` (solo imagen sobre la voz, nuevo en `cortar.py`); estilo `estilos/estilo_gg_pov.json` (keyFit 0,67 = ancho real de Poppins Bold; con 0,56 las claves largas se salían). Dudosas sin confirmar: "Zakia" (Whisper: Saquia) y "Casa ~de Esencia" (se oye "de", se muestra Casa Esencia). |
Pendiente: "Video 1" (`1sSraGsk5XU01h1yNWXsJYj5wyNDhymRy`) trae 1–4.MOV y solo se editó 1. Las 13 tomas de "Te han hecho creer" coinciden en parte (mismos tamaños) con las del POV.
Pendiente del cliente: video de Omar hablando ("Te han hecho creer…"): su carpeta solo trae 10 s de baño. Faltan tomas de recámaras.

## Flujo: videos hablados (APROBADO con anuncio3 v9 — usar siempre este)
**Un comando:** `bash $W/scripts/anuncio_completo.sh <carpeta> <nombre> <spec.json> [estilo] [sfx_extra.json]`
(corta → transcribe por tramos → uniones → páginas → `aplicar.py` → `subir_claves.py` → render → mux). Antes, a mano:
1. **Revisar el crudo** con `trozos.py` + energía a 20 ms + mosaicos: quitar conteos ("uno, dos…"), frases ajenas al guion
   ("¿me pasas esta agua?"), trabas/repeticiones (quedarse con la toma completa) y pausas de "se queda pensando".
   Tramos exactos (4º elemento `1`): ~0,12 s tras la última palabra y ~0,12 s antes de la siguiente → huecos ≤ 0,45 s.
   **No cortar gestos con intención** (golpes al bolsillo = dinero) y **nunca cámara lenta** para tapar tomas: recortar.
2. Guion marcado en `$W/guiones/X.txt` (`*clave*`, `_acento_`, `[grupo]`, `~oculta`). Nombres: **Omar** (asesor), Grupo Garce.
3. Estilo `$W/estilos/estilo_gg.json` (`estilo_gg_claro.json` en exteriores): Poppins 300 70 px blanco + Playfair itálica;
   clave Poppins 700 **amarillo tornasol tipo mica** (`keyGrad` + `keyGlow`, opacidad 0,9), detrás de la persona (`behind: "clave"`).
4. `subir_claves.py` (después de `aplicar.py`, antes del render): clave + lo de antes **encima de la cabeza** completa;
   lo de después baja al pecho (`ady`); **ningún subtítulo sobre la cara**.
5. Sonidos: **solo myinstants** (`mi-reel/sfx/myinstants/`): whoosh en cortes, pop en grupos, monedas en gestos de dinero
   (`--sfx-extra` con `[{t, archivo, db, alinear}]`) + `monedas.py` (monedas/billetes dibujados saliendo del bolsillo).
6. Voz: original con `--limpiar-voz` (ligera). Si piden menos eco: `voz_limpia.py corte.mov voz.wav 30 1 3 <rt60> <sobre> <piso> <mezcla> original`
   (suave = 0.5 0.8 −8 0.6; medio = 0.6 1.2 −12 0.85) y `remezclar.py` pega el audio nuevo al video ya renderizado.
   La versión fuerte (0.8 2.0 −20 1.0 clara) **no le gustó** al cliente.
7. Música `musica/bed_117.wav` a −10 dB bajo la voz; máster −13,5 LUFS.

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
- **Recorridos con recuadro selfie (video1)** y **tomas sin personas (amenidades)**: NO usar `behind:"clave"` ni `subir_claves.py`
  (el matte toma el recuadro o los edificios y tapa la clave). En props: `behind:false`, `keyMaxW 0.86` (margen lateral) y en video1
  cada página con su borde superior en 0,295·H (debajo del recuadro, que ocupa x 0,62–1, y 0–0,28); en amenidades `y 0.24`.
- **Zonas del piso interior = LOSETAS (aprobado como dirección, v4 de video1):** `zonas_losetas.py clip losetas.json salida` marca
  losetas completas con relleno + juntas iluminadas, en ola de cerca a lejos; sigue el plano del piso (LK + homografía) y re-ajusta
  la cuadrícula a las juntas en cada cuadro. Cuadrícula del cuadro clave con `losetas.py`: leer 2 juntas de cada familia en la imagen
  con CLAHE (puntos de fuga) → `H_de_fugas(vA, vB, f=886, hc≈2.4–2.7)` + `fase()` + `ajustar()`; comprobar con `calibrar()` que salga
  f≈886 y error <0,01 (losetas cuadradas). La búsqueda automática de orientación NO es fiable. Specs en `specs/v1_losetas.json`
  (v5 aprobada en dirección: sala u1–4 × v−1–10 hasta la puerta; cocina u0–8 × v1–9 de la tubería a la columna; el cliente pidió
  áreas GRANDES). **Estacionamiento = donde está el carro** (no el andador): concreto entre la grava y el carro, zona sin rejilla
  (`rejilla:false`, contorno + relleno, `muestra` de color en concreto en sombra). Pasto: `zonas_suelo.py` (suave).
- (Anterior) Luz suave: `zonas_suelo.py` (v3 de video1, el cliente notó la de `zonas.py` "rara"): forma del polígono
  seguido (de `zonas.py ... --solo-seguir` → `.polys.json`) SIN filo dibujado, borde difuminado hacia dentro, la mano/objetos no se
  iluminan (oclusión por color a*b*), barrido de lejos a cerca al entrar. Se lee como luz natural. No recortar la forma por color
  en interiores: piso y muros blancos tienen el mismo color. Uso: `zonas_suelo.py corte.mov zonas.json salida.mov --polys X.polys.json [--previa]`;
  luego `aplicar.preparar(salida, public/replica/gg_X/clip.mp4)` y re-render (no hace falta rehacer subtítulos ni audio).
- Al recortar pausas en un video con zonas iluminadas, remapear `zon/*.json` (corte viejo → fuente → corte nuevo) y repetir `zonas.py`.

## Montajes a ritmo: v3 (dic 2026)
- Títulos de `GarceRitmo.tsx`: palabras `clave` en amarillo tornasol tipo mica (`KEY_GRAD`, mismo degradado de `estilo_gg.json`) con brillo
  amarillo + sombra oscura doble (sobre fondos blancos se perdía). Nada más cambió en B.
- **"En el A se corta el audio"**: "Tame" trae 1,04 s mudo al inicio y pausas casi mudas (−35 dB, ~0,7 s) antes del drop
  (1,42–2,16; 4,30–5,06; 7,20–7,96; 10,06–10,82). En B las tapaban los efectos; en A quedaban al descubierto. Arreglo sin mover la
  sincronía: `subida_1` que termina en 1,04 y `whoosh_4` con pico al final de cada pausa (db 0), y los efectos sintetizados de A
  cambiados por los de myinstants (`golpe_1`, `impacto_1`, `subida_1`, whoosh). Plan en `ritmo/sfx_A_myinstants.json`
  → `mezclar.mezclar(cancion.wav, plan, mi-reel/public/replica/ritmo2/mix_A3.wav, -14, -1.2)`; `props_A.json` apunta a `mix_A3.wav`.
