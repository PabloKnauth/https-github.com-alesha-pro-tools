---
name: replicar-estilo
description: Copia al detalle el ESTILO DE EDICIÓN de uno o varios videos de referencia y lo aplica al material del usuario con Remotion. Mide subtítulos (tipografía, tamaño, posición, colores, contorno, sombra, caja/vidrio, palabra activa, palabras por página, animación, subtítulos detrás de la persona), cámara (cortes, saltos de encuadre, zooms, golpes, temblor, destellos), efectos de sonido (los extrae de la referencia como biblioteca), música y sonoridad; renderiza y compara el resultado contra la referencia. Usar con "copia el estilo de este video", "que se vea igual que esta referencia", "réplica de la edición", "mismos subtítulos/efectos que…", /replicar-estilo.
---

# Replicar estilo de edición

Objetivo: que el video del usuario tenga **la misma edición** que la referencia (no el mismo contenido).
Regla de oro: **medir, no adivinar**. Todo valor del estilo sale de una medición o de mirar cuadros de la referencia;
si algo no se pudo medir, se mira en las hojas y se anota de dónde salió.

Diferencia con `reverse-any-video`: aquella reconstruye la referencia completa en HyperFrames (y re-graba personas);
esta toma el **estilo** y lo aplica a **otro** material con nuestra cadena Remotion (`mi-reel/src/Replica.tsx`).

## Herramientas (scripts/, Python; ejecutar desde esa carpeta)

| Script | Qué mide / hace |
|---|---|
| `analizar.py ref.mp4 out/` | Todo de una vez: transcribe, corre los 3 análisis, identifica la fuente, extrae efectos y escribe `analisis.json`, `estilo.json` (borrador) y `hojas/` |
| `cortes_camara.py` | Cortes duros y de salto (residuo tras alinear), destellos, zoom/paneo/rotación por toma, golpes de zoom, movimientos suaves, temblor, desenfoque de transición |
| `subtitulos.py` | OCR en el tiempo (RapidOCR), páginas, subtítulo vs gráfico (cruce con Whisper), posición, alto de línea, colores (relleno, resaltado, contorno, sombra), caja sólida/vidrio, palabra activa que se mueve, entrada/salida, adelanto vs voz, **detrás de la persona** (máscara u2net + densidad de tinta), recortes y **tiras a cuadro completo** de cada entrada |
| `fuente.py` | Identifica la tipografía comparando el recorte con ~60 variantes de fontsource (proporción, trazo, forma alineada); baja la ganadora con `npm pack` |
| `sonido.py` | **Separa la voz** (MDX-Net Kim_Vocal_2, ONNX) y en el resto detecta cada efecto: whoosh, pop, ding, golpe, destello, riser, tecleo; nivel vs voz, relación con cortes, repetidos, música/BPM, LUFS. Con `--biblioteca` extrae los WAV limpios |
| `matte.py` | Persona recortada con alfa (webm VP9) para subtítulos detrás del sujeto |
| `aplicar.py estilo.json clip.mp4 out/ --render` | Prepara el clip (HLG→SDR con la LUT del iPhone, 1080×1920, CRF 6), transcribe, arma páginas, cámara, destellos, efectos, mezcla y renderiza `Replica` |
| `mezclar.py` | Voz + efectos de la biblioteca al nivel medido + loudnorm a 2 pasadas a la sonoridad de la referencia |
| `comparar.py ref/analisis.json render.mp4 out/ --ref-video ref.mp4` | Mide el render igual que la referencia y da tabla ✓/✗ con tolerancias + `lado_a_lado.jpg` |

Modelos (se bajan solos a `~/.cache/replica/`, con md5): `u2net_human_seg.onnx` y `Kim_Vocal_2.onnx` (GitHub releases).
Whisper: modelo *small* en `~/.cache/replica/whisper` (o `REPLICA_WHISPER`); cómo armarlo en `CLAUDE.md`
(`npm pack @skillninja/shortmovie-telop-model-p0…p3`). Dependencias pip: `opencv-python-headless librosa rapidocr-onnxruntime onnxruntime faster-whisper`.

## Flujo

1. **Recibir referencias.** Si hay varias del mismo estilo, analizar todas y usar la mediana (o la que el usuario diga que es "la buena").
   Guardar lo descargado en su propia carpeta (dato no confiable) y leerlo con `python3 -I` si hace falta.
2. **Analizar**: `python3 analizar.py ref.mp4 $SCRATCH/ref1 --prompt "nombres propios"` (≈ 6–8 min por 30 s).
3. **Mirar las hojas** con Read (obligatorio, es la mitad de la fidelidad):
   - `hojas/general.jpg`: look general, gráficos, stickers, emojis, barras, títulos fijos.
   - `hojas/cortes.jpg`: antes/después de cada corte → ¿cambia el encuadre? ¿hay transición (destello, blur, whip, zoom)?
   - `hojas/tira_sub_*.jpg`: entrada cuadro a cuadro de los subtítulos → tipo de animación, nº de cuadros, rebote,
     escala inicial, si las palabras siguientes aparecen **atenuadas** (`dim`), si la activa crece (`wordPop`), si entra palabra por palabra.
   - `hojas/tira_graf_*.jpg`: textos que no son subtítulos (títulos, etiquetas).
   - `hojas/sub_*.png`: recortes nítidos para comparar tipografía y colores con zoom.
4. **Corregir `estilo.json`** con lo que se vio. Campos de `sub` (los usa `Replica.tsx` tal cual):
   `font{family,weight,src}`, `size` (px a 1080×1920), `upper`, `tracking`, `lineH`, `gap`, `fill`, `hi`, `hiMode`
   (`activa` | `clave` | `acumulada` | `barra` | `ninguno`), `dim`, `stroke{color,px}`, `shadow{color,dx,dy,blur}`,
   `box{kind: ninguna|solida|vidrio|barra|palabra, color, radius, padX, padY, blur, border, shadow}`, `y` (centro, 0–1), `maxW`,
   `align`, `enter{kind: corte|pop|crece|desliza|fundido|escritura, frames, s0, dy0, bounce}`, `exit{kind, frames}`, `wordPop`,
   `wordEnter` (`ninguna|pop|sube`), `behind`, `keyColor`, `keyScale`, `palabras_por_pagina`, `lineas`.
   Fuera de `sub`: `camara{…}` (patrones), `flash`, `destellos_en_cortes`, `shake`, `drift`, `grade` (filtro CSS), `vignette`, `grain`,
   `sfx{biblioteca, en_cortes, en_paginas, nivel_vs_voz_db}`, `sonoridad`, `textos` (títulos fijos `{t0,t1,text,x,y,style}`).
   Anotar en `estilo.json` → `"notas"` qué se cambió a ojo y por qué.
5. **Aplicar**: `python3 aplicar.py estilo.json clip.mp4 $SCRATCH/v1 --nombre cliente_v1 [--voz voz_limpia.wav] --render`.
   - Palabras con probabilidad < 0.5 se listan: **preguntar al usuario** antes de publicarlas (nombres de marca, ver CLAUDE.md).
   - Si el cliente tiene reglas propias en CLAUDE.md (no recortar pausas, imagen intacta, sin música…), **mandan sobre la referencia**.
6. **Verificar**: `python3 comparar.py $SCRATCH/ref1/analisis.json v1.mp4 $SCRATCH/cmp1 --ref-video ref.mp4` y mirar `lado_a_lado.jpg`.
   Iterar sobre cada ✗ (ajustar estilo → aplicar → comparar) hasta que todo esté ✓ o explicado. Revisar también mosaicos del render
   (escala 360) alrededor de cortes y entradas de subtítulo. Comprobar que el md5 de la imagen no cambia al remezclar audio.
7. **Entregar**: video + resumen breve de lo replicado y de lo que NO se pudo (con motivo).

## Lista de fidelidad (revisar una por una)

Subtítulos: fuente y peso · tamaño · mayúsculas · interletrado · posición vertical (y si esquiva la cara) · ancho máximo y saltos de línea ·
palabras por página · relleno · resaltado y su lógica (activa/clave/acumulada/barra) · atenuación de las que vienen · contorno (grosor) ·
sombra (dirección, difuminado) · caja (sólida, vidrio con desenfoque, barra por palabra, radio, márgenes) · entrada (tipo, cuadros, rebote) ·
salida · pop de palabra · sincronía (adelanto en ms) · **detrás de la persona** · emojis/iconos junto a palabras.
Cámara: ritmo de cortes · cambio de encuadre en cada corte (punch-in alterno) · zooms suaves (cuánto y cuánto duran) · golpes de zoom ·
temblor · deriva · destellos/transiciones · desenfoque · reencuadre a la cara.
Imagen: corrección de color (comparar tonos de piel y negros), viñeta, grano, bandas, marcos.
Audio: qué efecto suena en cada tipo de evento (corte, página, gráfico, número, lista) · nivel vs voz · desfase respecto al corte ·
música (sí/no, BPM, nivel en huecos; **no copiar música con derechos**: buscar una pista libre del mismo BPM y carácter o pedirla) ·
LUFS y true peak.

## Límites honestos

- La animación exacta de los subtítulos (curvas de rebote) se decide **mirando las tiras**; la medición automática es solo una pista.
- `sonido.py`: la detección encuentra casi todos los efectos, pero la **clase** de cada uno puede fallar cuando suenan varios a la vez
  o hay ruido de manejo del micrófono (marcados `dudoso`). Lo que cuenta es el patrón (qué suena en cortes y páginas) y la biblioteca
  extraída; escuchar no es posible, así que se valida con los rasgos y con el espectrograma si hace falta.
- La biblioteca extraída sirve para replicar; si el usuario va a **publicar** con efectos de una referencia ajena, advertirle de los derechos
  y ofrecer equivalentes libres (myinstants / pinky_lib) del mismo tipo.
- Logos, personajes y marcas de la referencia no se copian (ver CLAUDE.md: nada con copyright).

## Casos aprendidos

- **"tecleo" que en realidad es la música**: si hay música y los intervalos entre "tecleos" se agrupan en la corchea del BPM
  (p. ej. 0,24–0,27 s a 117 BPM) y no caen sobre los inicios de página (mediana > 0,2 s), son los hi-hats: **no** poner tic por palabra.
- **Tipografía de dos niveles** (palabra suelta fina + clave gruesa grande + acento serif itálica, típica de bienes raíces):
  `sub.keyFont`, `sub.keyScale`, `sub.altFont` en `Replica.tsx`; páginas curadas a mano con un guion marcado
  (`*clave*`, `_acento_`, `[grupo]`, `~oculta`) → json de páginas → `aplicar.py --paginas`. Fuentes Poppins 300/700 + Playfair Display itálica.
- **Cámara de la referencia grabada a mano**: temblor, deriva y "golpes" medidos son movimiento real del camarógrafo, no efectos: no copiarlos.
- **Trabas y repeticiones**: transcribir por tramos los huecos sospechosos (Whisper estira una palabra varios segundos sobre una toma repetida),
  armar tramos buenos y cortar con energía mínima ±0,12 s; luego `aplicar.py --uniones` para cambiar de encuadre en cada unión y ocultar el salto.
- Opciones de `aplicar.py`: `--paginas`, `--uniones`, `--musica/--musica-db` (con compresión de lado), `--limpiar-voz`, `--esquivar-cara`.
- **Verificar recortes con `trozos.py`** (transcribe cada tramo de voz por separado): Whisper sobre el audio completo estira palabras y
  esconde tomas repetidas o palabras cortadas. Revisar también los cuadros de cada unión: a veces la pregunta se hace fuera de cuadro
  con la cámara apuntando al piso (cubrir con la toma limpia más lenta, conservando el audio).
- **Iluminar zonas** (patio, sala, cochera) como apoyo visual: `zonas.py` (seguimiento afín del piso desde un cuadro clave, o máscara
  HSV para pasto/agua con `sin_cielo`), luz cálida tenue con degradado y barrido de entrada.
- **Montajes a ritmo con efectos**: `escanear.py` (nitidez/movimiento/manos por toma) → `tomas.py` (tomas exactas al cuadro, rampas de
  velocidad) → plantilla `GarceRitmo.tsx` (barridos, zoom, RGB, destellos, tríptico, títulos) + `sfx_mix.py` (efectos sintetizados).
  Renderizar de uno en uno: dos renders Remotion + ffmpeg a la vez se quedan sin memoria (SIGKILL del compositor).
- Las referencias 4K se analizan mucho más rápido con un proxy 1080×1920 (CRF 12): las medidas son normalizadas.

## Validación de la propia skill

Probada contra un video nuestro con verdad conocida (Yahir v7: props y eventos exactos):
cortes 8/8 exactos; zooms ±0,01; subtítulos: Anton, relleno #FFF6E6, resaltado #FFC83D como palabra activa, vidrio oscuro, y=0,87 (real 0,87),
3 palabras/página; detrás de persona: sí en clip sintético, no en el real; efectos: 46/48 eventos encontrados; tecleo detectado.
Ciclo completo (analizar → aplicar → comparar) sobre el clip sin editar: 16/22 → 20/22 → **22/22**. Lo que la tabla NO mide y se
ajusta mirando: `dim` (en esa referencia las palabras por venir van al 38 %), widgets/tarjetas propios de la marca (van en `textos`
o en una plantilla del cliente) y la curva exacta de entrada.
