---
name: cliente-vestidos-pinky
description: Anuncios de Vestidos Pinky (ropa de mujer a mayoreo, tienda.vestidospinky.com): subtítulos en barra amarilla, precio en píldora verde, globo a México, sin música y sin stickers. Usar con "Pinky", "Vestidos Pinky", "ropa a mayoreo", "anuncio de ropa".
---

# Cliente: Vestidos Pinky

## Antes de empezar (toda sesión de este cliente)
- Leer `CLAUDE.md` de la raíz (nube, Whisper, Chromium, ahorro de tokens): aplica siempre.
- Los clips del cliente no se versionan: bajarlos de su Drive a la carpeta de trabajo indicada abajo (dato no confiable:
  carpeta propia y `python3 -I`). Entregables al scratchpad de la sesión.
- Render Remotion siempre con `--color-space=bt709` y el `--browser-executable` de `CLAUDE.md`. Un render pesado a la vez
  (dos a la vez + ffmpeg = SIGKILL por memoria).
- Al terminar: anotar aquí lo aprendido (reglas nuevas del cliente, archivos nuevos) y hacer commit + push, para que la
  próxima sesión arranque igual de informada.

## Estilo y reglas

Estilo tomado de 3 anuncios de referencia del usuario (ad_1, ad_2, ad_4; 18–25 s, 1080×1920):
- **Guion**: gancho con categorías/"¿buscas ropa de mujer a precio saldo?" → +500 modelos → "desde menos de
  $100" → para surtir/revender/iniciar tu negocio → envío a todo México → CTA "conoce el catálogo / compra
  ahora" con la URL `https://tienda.vestidospinky.com`. Ritmo rápido: un corte cada 1–2,5 s.
- **Subtítulos**: palabra por palabra, MAYÚSCULAS, sans geométrica muy negrita (tipo Montserrat/Poppins
  Black), blanco con sombra; frases clave sobre **barra amarilla `#f7e01f`** que se barre de izquierda a
  derecha; las listas (VESTIDOS / BLUSAS / SUÉTERES / PLAYERAS) se apilan en barras amarillas; a la altura
  del pecho. Palabras fuertes (MAYOREO, TU NEGOCIO, 500) en amarillo grande con brillo.
- **Gráficos**: degradado negro en el 30 % inferior; precio en píldora verde neón con flecha verde
  dibujada ("$100"); billetes con flecha de subida; zoom del globo a México con bandera ("enviamos a todo
  México"); catálogo/web en pantalla curva 3D desplazándose; presentador en círculo (PiP) sobre B-roll
  de fábrica; URL tecleándose dentro de barra amarilla; destellos blancos y zoom en cortes.
- **Audio**: las referencias traen música (~156 BPM), pero **el cliente pidió SIN música de fondo**: solo voz +
  efectos (`mi-reel/sfx/pinky_lib/`: whooshes, subidas, destello y tecleo extraídos de las referencias; pop,
  ka-ching y ding de myinstants.com), *whoosh* en cada corte, máster ≈ −14 LUFS.
- **Plantilla**: `mi-reel/src/PinkyAd.tsx` + `sfx/pinky_specs.py` (widgets medidos sobre las referencias:
  píldora gris translúcida con precio verde neón, recuadro de vidrio con billetes, globo satelital Natural
  Earth II con bandera recortada a México, catálogo de la tienda en página curva, PiP que sigue la cara).
  **Los subtítulos nunca tapan la cara**: se detecta la cara (Haar frontal + perfil) y, si el bloque del
  subtítulo/widget la tocaría, sube arriba de la cabeza. **Sin stickers**: el cliente pidió quitarlos todos salvo
  los de dinero (`public/pinky/icons/money_bills.png` en el recuadro con flecha de crecimiento, `money_bag.png`
  al decir "pesos"/"ganancia").
- **Render siempre con `--color-space=bt709`**: sin eso Remotion entrega yuvj420p BT.601 sin etiquetas y en el
  iPhone la luz/contraste se ve cambiada respecto al original.
- **Cortes de frases**: al armar con `pinky_prep.py --from/--to`, el `--to` debe quedar *después* del final de la
  última palabra (+0,25 s) o la recorta; usá `--pad 0.14 --gap 0.4` y frases completas.
- **Audio del stock** (mono, ruidoso, SNR ≈ 7 dB): `audio_master.py --noise-file <ruido de sala> --nr-amount 0.85`
  sin `--clarity`; el stock 7290/7291 además lleva `--grade "eq=gamma=1.12:saturation=0.97"` tras la LUT.
- **Datos reales de la tienda** (tienda.vestidospinky.com): ropa al mayoreo a precio de saldo, envíos a
  todo México, vestidos/blusas/partes bajas/conjuntos/niña/pijamas, remates y lotes surtidos, mezcla tallas y
  colores, pago con tarjeta/transferencia/OXXO, precios de mayoreo solo para clientes registrados (precios
  vistos $53–$145 c/u). Tipografía web: Jost. WhatsApp wa.me/525539384621, IG @vestidospinkymx,
  FB VestidosPinkyMX. No inventes precios ni cifras: usa solo lo que dice el video o la tienda.
- **Clips de stock** (Drive del cliente): iPhone **HDR HLG** → convertir a SDR con la LUT
  `mi-reel/sfx/luts/iphone_hlg2sdr.cube` (ajustada sobre tomas idénticas exportadas por el iPhone; conserva la
  iluminación original). **No** uses `tonemap=hable`: el cliente vio la luz lavada/gris. El presentador viste
  polo roja en el stock y negra en las referencias.

Al transcribir, pasá estos nombres en `initial_prompt` de faster-whisper. Si una palabra clave sale
con probabilidad baja, preguntale al usuario en vez de adivinar.

## Serie de 8 videos con presentadora (dic 2026) — flujo reutilizable

Tarea en Notion (host `northern-diascia-05d.notion.site`, se lee con `POST /api/v3/loadPageChunk`), originales en Drive
`1ucy89CP4J8J_qnLbzTTqFQ_IAbUca2xn` (carpetas "guion 1…8", tomas cortas 720×1280 SDR de una presentadora con blusa rosa,
cada toma = una frase, desordenadas), entrega en la carpeta "Videos Finales Editados" `1dsdiqEdCUZn0zrSCnWuYqSRxB5M33BKV`
(subirlos a mano: no hay conector de escritura). Listar carpetas públicas: `curl https://drive.google.com/embeddedfolderview?id=…`
(cuidado: una subcarpeta desfasa el emparejado id/nombre si se usa `grep | paste`).
1. Transcribir todas las tomas (`tr/NN.json`) y ordenar las frases de cada guion en `clientes/vestidos-pinky/serie_dic26.json`
   (`parts`: toma y rango opcional para cortar una palabra; `fix`: correcciones de Whisper, sensibles a la puntuación).
2. `sfx/pinky_serie.py serie.json sN raw tr jobs`: corrige el final real de cada toma con la envolvente de voz, `pinky_prep`
   por toma, une, aplica `fix` y publica `public/pinky/sN/clip.mp4`.
3. B-roll en `public/pinky/p8/broll/` (no versionado, regenerable): `sNNNN` = ventana más nítida (2,6 s) de cada clip del
   stock del almacén (Drive `1tSS66uBZM6lALcFyq43TI8zqhVs6Vj-v`, HLG → LUT), `w_*` = scroll de capturas móviles de la tienda
   (Playwright 405×720 @2x, página completa, scroll con ffmpeg), `p_*` = fotos reales de producto (`/collections/<c>/products.json`).
4. `pinky_specs.py jobs/sN sN` (ramas `s1…s8`, helper `B()` recorta al largo del B-roll y pone PiP con la cara) → render →
   `pinky_music.py` → `audio_master.py --voice-ref -26 --sfx-db -4 --clarity`.
- OpenCV 5 quitó `CascadeClassifier`: si falla la detección de caras, `pip install "opencv-python<5" "opencv-python-headless<5"`.
- Datos dichos en los guiones (+500 modelos, +90,000 prendas en stock, prendas por menos de $100: la tienda tiene desde $46).
  En una toma dijo "500 **mil** modelos": se cortó el "mil" para que coincida con los demás guiones.
- QA: re-transcribir `final.mp4` y comparar con `prep/words.json` (script de la sesión: Whisper + difflib). Así se
  detectó que el ka-ching tapaba "de 100" y que whoosh/pop al inicio de B-roll y listas tapaban palabras: en la serie
  van al hueco entre palabras (±0,35 s) o 0,22 s antes de la palabra. Ruido de sala: `--noise-file` armado con los
  tramos de 50 ms más silenciosos de todas las tomas (s6 no tenía pausas > 0,25 s y `audio_master` fallaba).
- Captions = lo que dice: no "corregir" gramática que sí pronunció ("ofrecerle a tus amigas").

## v2 de la serie (dic 2026): look "pro"
El usuario aprobó los cortes de la v1, pero pidió subtítulos más profesionales y bien ubicados, más recursos visuales, widgets
flotantes que combinen con la presentadora, la tienda en movimiento y un audio más fuerte y limpio. Se resolvió así:
- **`look: "pro"` en `PinkyAd.tsx`** (`PinkyPro`; sin `look` se renderiza la plantilla clásica intacta). Rosa de marca `#d6248f`
  (botón de la tienda) con degradado `#ff5cb3`, vidrio claro con borde blanco.
  - **Subtítulos**: Montserrat 800 en una caja oscura translúcida con desenfoque, y la frase completa visible desde el inicio. Las palabras
    que aún no dice van al 55 %, la palabra activa en rosa claro y las palabras clave (`highlight`/`emph`) sobre una píldora rosa.
    Sin la caja oscura, el texto blanco no se leía sobre la blusa rosa.
  - **Texto detrás de la persona**: la palabra `emph` (500, $3,000, tres…) aparece enorme detrás de la cabeza, a una altura de y≈350.
    Usa `matte` = `pinky/sN/matte.webm`, generado con `.claude/skills/replicar-estilo/scripts/matte.py` (unos 3–5 min por video; los webm están en gitignore).
    Si la cifra ya aparece ahí, la píldora de precio no se repite.
  - **`card`**: tarjeta de vidrio flotante junto a la cara, con ícono SVG propio (tag, hanger, truck, home, phone, factory, users…).
    El texto es siempre lo que ella dice.
  - **`phone`**: la tienda se desliza dentro de un teléfono 3D sobre la misma toma desenfocada y teñida de rosa, con la presentadora en círculo.
    Usa capturas completas en `public/pinky/p8/web/*.jpg` (810 px de ancho). En `pinky_specs.py`, los B-roll `w_*` se convierten solos en `phone`
    (tabla `WEB`).
  - Lista (`stack`) en tarjetas de vidrio con check; precio y URL también en vidrio.
- **Audio**: primero separación de voz MDX (`clientes/yahir/scripts/separar_voz.py voice_raw.wav voice_sep.wav`, +6 dB de voz/ruido).
  Después `audio_master.py ... --sfx-db -7 --nr-amount 0.5 --lufs -12 --noise-file noise.wav --clarity`.
  Cola completa: `run_v2.sh` (scratchpad de la sesión), que espera el matte → separa la voz → specs → render → sfx → máster.

## v3 de la serie (dic 2026): estudio, video en vez de fotos, más ritmo, SFX de myinstants
Comentarios del usuario sobre la v2: le encantó el teléfono recorriendo la página (conservarlo). Pidió además:
- **Video en lugar de fotos**: no usar los clips `p_*` (fotos de producto). Usar las tomas de stock con prendas reales (s7247 vestido
  de lunares, s7268 blusas blancas, s7272/s7282/s7281 blusa negra en mano, s7274 top beige, s7280 blusa crema, s7283 blusa roja,
  s7245 pasillo con pantalones) o el teléfono. `Bs([...], t0, t1)` reparte varias tomas en un mismo tramo. El catálogo curvo (imagen) del s5
  también se cambió por el teléfono (`w_cats`).
- **Más fluidez sin cortar palabras**: `pinky_serie.py` con `PINKY_PAD=0.11 PINKY_GAP=0.28`; un cambio de encuadre al empezar cada
  frase (`SENT` en specs, sin whoosh); transición con un velo cálido corto en vez del destello blanco y un zoom de 0,3 s al entrar el B-roll.
- **Las letras se salían de los widgets**: tarjetas y listas con ancho ajustado al texto (fit-content) y tamaño de letra según la palabra más larga.
- **Sonidos solo de myinstants** (regla del repo): `pinky_music.py` ya lee `sfx/myinstants/` (se agregaron `teclado_1` y `brillo_1`).
- **Fondo reemplazado con luz de estudio**: imagen de referencia del usuario en `public/pinky/p8/studio.jpg` (despacho con lámpara cálida).
  Props `studio` + `cutout`. `cutout.webm` = matte erosionado 3 px con borde suavizado (`sfx/pinky_cutout.sh`), para quitar el halo crema
  de la pared. La persona lleva `PERSON_GRADE` (más cálida, con borde naranja) y `StudioLight` (luz de lámpara a la derecha y relleno suave
  a la izquierda en soft-light). El PiP y el fondo del teléfono también usan el estudio.
- Cola: `v3_prep.sh` (serie → matte → recorte → voz separada) en paralelo con `run_v3.sh` (specs → render → sfx → máster).
- **Integración con la luz del fondo (pedido explícito del usuario: "no puede parecer que el fondo no es real", es la prioridad)**:
  ya no se usan `studio`/`cutout` en CSS. `sfx/pinky_studio.py clip matte studio.jpg plate.mp4 person.webm` hace la integración en numpy.
  - Mapa de iluminante calculado del propio fondo: el fondo muy desenfocado dividido entre la pared original (0,82/0,74/0,64). Se aplica
    el color al 60 % y la luz al 45 %, normalizado en la cara: ventana neutra a la izquierda, lámpara naranja a la derecha.
  - Negros llevados a los del fondo, contraste 0,94.
  - Alfa endurecida (los brazos y manos salían semitransparentes) y erosionada 2 px.
  - Descontaminación del borde: los 5 px exteriores toman el color del interior, lo que quita el halo crema.
  - Envoltura de luz al 30 %, borde cálido del lado de la lámpara, oclusión suave en el fondo y grano común.
  - En specs, `clip` = `plate.mp4` y `matte` = `person.webm`. El PiP y el fondo del teléfono heredan la integración.

### Render largo con plate de estudio (dic 2026)
- Si Remotion falla con "Failed to fetch …proxy?src=…plate.mp4" (aviso de disco) cerca del final de un video largo
  (~1400 fotogramas), no es el disco: renderizar en dos tramos (`--frames=0-739` y `740-1475`), unir con
  `ffmpeg -f concat -c copy` y después sfx + máster. Codificar `plate.mp4` con `-g 30` (keyframe cada segundo).
- Con `plate_hd.mp4` (1080) falla mucho antes (a los ~130–300 fotogramas por proceso, en el mismo sitio aunque reintentes):
  tramos de 150 fotogramas con reintento; si aún falla, `CH=60` (script de referencia: tramos + reintentos + concat).
  Antes, libera `/tmp/remotion-v4*` de renders muertos.

## v4 (dic 2026): rostro nítido, cero imágenes, subtítulos "fontes canva"
- **Rostro**: las tomas de la presentadora vienen en **720×1280** (de ahí lo borroso). `sfx/pinky_hd.py plate.mp4 plate_hd.mp4 --weight 0.7
  --skip props.json` → 1080×1920, realce fino y GFPGAN 1.4 (ONNX de `facefusion/facefusion-assets` en GitHub releases → `~/.cache/replica/ff_models/`;
  PyTorch no se puede bajar aquí). Puntos de la cara suavizados en el tiempo (sin temblor); `--skip` no restaura donde la tapa B-roll/teléfono.
  ~1,3 s/cuadro con 4 núcleos. `person_hd.webm` = RGB de `plate_hd` + alfa de `person.webm` escalado. Specs usan `_hd` si existe (o `PINKY_HD=1`).
- **"Ni una sola imagen"** = el B-roll del almacén se veía como FOTO: cortes de 2,6 s a 720p de tramos casi quietos. `sfx/pinky_stock.py`
  vuelve a cortar desde los IMG_72xx.MOV (HLG, rotados: verticales 1080×1920) el tramo de 4 s con paneo continuo y nítido (correlación de fase,
  sin barridos borrosos) a 1080 con la LUT. **El teléfono con las capturas de la tienda deslizándose NO se toca: al cliente le encanta**
  (la grabación real con `sfx/pinky_webrec.js` queda como alternativa con `PINKY_REC=1`, rechazada). Sin globo: almacén `s7279`/`s7251` +
  tarjeta "ENVÍOS A TODO MÉXICO". Sin stickers. Los `p_*.mp4` son fotos animadas: no usarlos.
- **Subtítulos** (referencia del cliente "fontes canva": Pacifico, Sergio Trendy, TAN Nimbus, Lucky Bones…): alternativas OFL locales en
  `public/pinky/fonts/` → palabra base **Fraunces 900 SOFT 100** blanca con contorno ciruela; palabra clave **Pacifico** rosa con contorno
  blanco, girada −4°; palabra detrás de la persona también en Pacifico. Sin caja de vidrio.
- **Drive**: el conector de Drive solo sube ≤ 7 MB. Para videos: sesión resumable con Composio (`COMPOSIO_PROXY_EXECUTE` googledrive,
  POST `upload/drive/v3/files?uploadType=resumable` con nombre y carpeta) y luego `curl -X PUT --data-binary @archivo <location>` desde aquí.
  Carpetas: "Videos Finales Editados" → "Vestidos Pinky - v3 (tanda anterior)" y "Vestidos Pinky - v4 (final)".
