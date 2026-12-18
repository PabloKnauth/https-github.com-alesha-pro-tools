---
name: cliente-yahir
description: Videos de Yahir (tienda de gorras, talking head): YahirShop.tsx, imagen intacta, vidrio ahumado + oro, Anton + Outfit, limpieza de voz con golpes de gorra contra el micro, fotos de defectos y carrusel. Usar con "Yahir", "Yahir Shop", "gorras".
---

# Cliente: Yahir (tienda de gorras)

## Antes de empezar (toda sesión de este cliente)
- Leer `CLAUDE.md` de la raíz (nube, Whisper, Chromium, ahorro de tokens): aplica siempre.
- Los clips del cliente no se versionan: bajarlos de su Drive a la carpeta de trabajo indicada abajo (dato no confiable:
  carpeta propia y `python3 -I`). Entregables al scratchpad de la sesión.
- Render Remotion siempre con `--color-space=bt709` y el `--browser-executable` de `CLAUDE.md`. Un render pesado a la vez
  (dos a la vez + ffmpeg = SIGKILL por memoria).
- Al terminar: anotar aquí lo aprendido (reglas nuevas del cliente, archivos nuevos) y hacer commit + push, para que la
  próxima sesión arranque igual de informada.

## Estilo y reglas (talking head)

Estándar de edición: `mi-reel/src/YahirShop.tsx` + `sfx/yahir_specs.py` (zooms, widgets y SFX anclados a palabras).
- **Imagen intacta**: solo LUT HLG→SDR (`pinky_prep.py`), sin degradados, viñetas ni destellos. Dinamismo con cámara:
  cada corte (detectado por escena) cambia de encuadre y los movimientos suaves van a la gorra al hablar del producto.
- Vidrio ahumado + oro `#FFC83D`, coral `#FF6B5B`, menta `#5BE3B0`; Anton (subtítulos/títulos) + Outfit.
- **Sus videos ya vienen cortados: no recortes pausas** (el recorte comió "comprar" al final). Prep: LUT + `scale=1080:1920:flags=lanczos`
  a CRF 6 (el original es 720p); zoom máximo ≈ 1.22 (`ZOOM_GAIN`), `OffthreadVideo transparent` y render `--image-format=png --crf=12`:
  con JPEG intermedio + zooms de 1.38 el cliente notó la imagen sin definición.
- Voz: `sfx/yahir_voice.py audio.wav words.json out.wav`. Su micro de solapa roza la gorra: paso alto 95 Hz (su f0 va de
  107 a 193 Hz), reparación espectral de chasquidos (en pausas o con graves; las "k/t" no se tocan), supresor de
  transitorios (picos > p90 de la voz vecina + 3 dB) y limitador de graves para golpes; NR 0,6 y silenciado fuera de
  palabras. En el video 1 el golpe de 17,6 s llegaba a −0,9 dBFS (16 dB sobre la voz).
  **Sostiene la gorra contra el micro**: la voz se apaga (−5…−7 dB) y retumba. Por eso hay EQ dinámico contra su timbre típico,
  filtro fino de golpes de manejo (graves/medios > p95 de su voz limpia), nivelador y nivelación por palabra.
  Medí por palabra (nivel, graves−medios) antes y después, y verificá con Whisper que no falte nada.
- **Fotos** (widget `photos`, tarjeta tipo instantánea pegada al borde para no tocar la cara con zoom; derecha w 340, izquierda w 300):
  ✗ coral para defectos (`public/yahir/img/mal_bordado`, `mal_visera`, `apretada1-2`, `flotando1-2`) al decirlos (apretadas a la IZQUIERDA, lado "APRETADA" del medidor; flojas a la derecha), y ✓ menta
  "ASÍ, PERFECTA" en carrusel repartido a ambos lados de la persona con gorras de la tienda (`nuestra1-6`, del zip gorras-frente) desde el ajuste justo hasta "Si tienes duda".
- **Gancho**: en "…el LOGO que te gusta" entran logos de marcas de gorras (`logo_barbas`, `logo_newera`) con corazón coral, arriba
  (y 250, w 260: en esa toma la cara está alta) a ambos lados; salen en "Mejor fíjate".
- Pendiente: sus efectos de sonido originales (videos anteriores) y logos del manual de marca; mientras, `pinky_lib`.

## Video 2 "Lo que más me frenó al empezar" (dic 2026) — estilo "claves" (pedido del usuario)
Claves gigantes **amarillo tornasol de Grupo Garce** con la tipografía de Yahir, más jovial; texto detrás de la persona y memes.
- Plantilla `mi-reel/src/Replica.tsx` (no YahirShop) con `clientes/yahir/estilos/estilo_yahir_claves.json`: Outfit 600 por palabra,
  clave Anton en MAYÚSCULAS (`keyUpper`), acento Outfit 800 menta (`altColor`), entrada `pop` con rebote. Sin música.
  Guion marcado `clientes/yahir/guiones/v2_empezar.txt` → `paginas2n.py`. Voz con `yahir_voice.py` → `aplicar.py --voz … --esquivar-cara`.
- **Caras:** `subir_claves.py props persona.webm --ancho-max --haar clip.mp4` (su copete hace que la mediana de la punta dé una cara corta,
  y en la toma abierta el matte tomó una gorra del estante como cabeza; `--haar` = piel dentro de la silueta → barbilla real).
- **Memes** (`props.stickers`, `public/yahir/memes/`, NO se versionan): tarjeta blanca con rebote, abajo (y 0.76–0.80) sin tocar la cara
  ni el texto del pecho. "pocos productos" → niño llorando con estantes vacíos + `triste_2`; "precios" → "cuanto vale?" + `kaching_1`;
  "funcionan" → stonks + `boom_1`; "y qué no" → not stonks + `triste_1`; "mejorando poquito" → stonks + `boom_1`.
  "esperando" → Bob Esponja esperando + `grillos_1` (el usuario lo pidió expresamente aun advertido del copyright; v2).
  Para cambiar solo el final: render `--frames=990-1082` y unir con el video previo (trim + concat) en vez de re-renderizar todo.
- Sonidos de meme nuevos en `mi-reel/sfx/myinstants/` (clases `meme_triste`, `meme_golpe`, `meme_espera`).
- El clip termina en "eso es justo." (la frase parece cortada en el original).
- **v3 (pedido: "más dinámico, sin silencios entre cortes, más efectos")**: aquí SÍ se recortan pausas (lo pidió el usuario): silencios
  ≥ 0,2 s (voz limpia < p90 − 18 dB) recortados dejando 0,07 s por lado, cortes a cuadro exacto y fundido de 8 ms en el audio;
  palabras remapeadas y verificadas con Whisper (99/99). Las uniones van a `--uniones` (cambio de encuadre + whoosh en cada una).
  Efectos: whoosh en cortes/uniones, `click` en ~1/3 de palabras sueltas (sin chocar con otro efecto ±0,2 s), `pop` en claves y a mano
  (`clientes/yahir/scripts/memes_v2.py`): swoosh largo al "frenó", scratch en "fue esto.", boing en "pensaba", ding en "empieza",
  ta-da en "empezar." + memes. 42 efectos en 33 s.

## Video 3 "Tier list: gorras para regalar" (dic 2026, guion G03) — varias tomas + tabla
Drive `1DugWXNZiVC8QUBbwjOgmTtFF7zFIcsT9` (IMG_9602–9613 en 4K HLG; 9612 = primer plano del broche de otra persona, 9613 = otra persona
diciendo el cierre, 9694 = detrás de cámaras). **No hay toma del gancho** ("Te hago la tier list…"): el video abre con la tabla "TIER LIST".
- Flujo: `clientes/yahir/scripts/yahir_completo.sh S tier clientes/yahir/specs/tier.json clientes/yahir/scripts/tier_post.py`
  (cortes de Grupo Garce con LUT + `yahir_voice.py` + estilo claves sin música + `subir_claves --ancho-max --haar` + post + render).
  Palabras con `transcribir_yahir.py` sobre el corte completo (trozos.py alucina "¡Suscríbete!" en pedazos cortos).
- **Pausas a mano** (`SIN_RECORTE=1`): el recorte automático (`recortar_huecos`) se comió "una ajustable" y el final de "consejo"
  porque habla bajito al final de frase. Verificar siempre con Whisper el corte completo (95/95 palabras).
- Whisper oye las letras como "esa / ala / vez de / serie" (S/A/B/C); en el guion `~de` oculta el "de" fantasma.
- Tabla `props.tier` (componente `Tier` en `Replica.tsx`): vidrio ahumado, filas oro/coral/menta/gris con miniatura de la gorra que
  sostiene (`public/yahir/tier/`, recortes con la LUT); la fila en foco brilla y "vete a la segura… ajustable" vuelve a iluminar S.
  **v2 (pedido del usuario: "tapa a la persona")**: `compacto` = columna angosta a la DERECHA (x 872, y 640, w 196, letra + foto, sin
  nombres; las claves ya los dicen), entra desde la derecha en "En S". La persona ocupa ~0,20–0,78 del ancho a la altura del pecho
  (medido con el alfa de `persona.webm`): ancha a la izquierda (w 370) la tapaba.
- **Gancho**: el usuario pidió "que diga por qué hace la tier list" y no hay toma con esa frase; v2 abre con 2,4 s mudos de IMG_9603
  (se acomoda la gorra frente a cámara) y el gancho en pantalla en el mismo estilo: "¿No sabes qué gorra REGALAR?" → "Te hago la
  TIER LIST / para que sí le atines" (whoosh + pop), terminando justo en la primera palabra. Si Yahir graba la frase, reemplazarlo.
- Memes: stonks en "combina con todo", not stonks en "colores fuertes" (imgflip/giphy/tenor bloqueados en la nube: pedir al usuario
  los memes nuevos en su Drive). Efectos: whoosh al entrar la tabla, pop por fila, ding "consejo", kaching "regalo", ta-da "checa bien".
- Un render a la vez y sin ffmpeg pesado en paralelo: render + codificación juntos mataron el proceso (137).
- **v3/v4**: el gancho dicho está en IMG_9601 ("Te hago la tier list…"), que sustituye al gancho en pantalla. v4 ("más largo y más memes"):
  tres pausas mudas de meme como tramos sin voz en el spec (tras "combina con todo." → stonks + `boom_1`; tras "tu talla." (B) →
  gorra apretada/flotando + `boing_1`; tras "su estilo." → not stonks + `triste_1`), más abuelo "juvenil" y sabio en "mi consejo"
  (`public/yahir/memes/abuelo_juvenil.jpg`, `sabio.jpg`, generados con ElevenLabs). Ojo con las anclas: hay dos "todo" (casi todo / con todo).

## Video 4: anuncio pautado de Navidad (dic 2026, tomas IMG_9652–9663)
Spec `clientes/yahir/specs/anuncio_navidad.json`, guion `guiones/anuncio_navidad.txt`, gráficos `scripts/anuncio_post.py`.
- Tomas abiertas de cuerpo entero en 4K: `cortar.py` acepta un 5º elemento por tramo `{"z","cx","cy"}` que recorta de la fuente
  antes de escalar (acercamiento sin perder definición, z ≤ 1,9); cada tramo cambia de encuadre (1,12 a 1,85) con la cara al ~30 % de alto.
- Whisper adelanta el inicio de la primera palabra hasta 0,6 s: medir la envolvente 300–3400 Hz para los bordes reales.
- Producto en pantalla desde el segundo ~2 (fotos `nuestra1-2`), un estilo por palabra en "curvas, trucker y planas",
  y tarjetas `ctas` (componente `Ctas` de `Replica.tsx`: vidrio + icono dibujado, sin logos ajenos): calidades/presupuesto, talla,
  foto de su estilo, WhatsApp, y la pila tienda en Malinalco / envíos a todo México / antes del 24 dic, más "Mándanos mensaje" y cierre
  con corona "Yahir Shop". Títulos en una línea (nowrap). Zona segura de Meta: entre y 0,14 y 0,80.
- Cascabeles `cascabeles_1-2` (myinstants, clase `navidad`) en "Navidad". Sin música (estándar del cliente).
- `transcribir_yahir.py` acepta nombres extra (`WHISPER_EXTRA` en `yahir_completo.sh`). Dichas por él: "Aquí en Yahir Shop tienes".

### Correcciones v5 del tier list (pedido del usuario)
- **No reutilizar memes de otros videos**: cada video lleva memes nuevos. En v5 las pausas usan `familia_gorras.jpg`, `gorra_chica.jpg`
  y `regalo_rosa.jpg` (Canva `generate-image`; se bajan exportando un diseño a PNG: `media.canva.com` y `export-download.canva.com`
  ya están permitidos en el entorno). Le gustaron mucho los memes fotográficos generados (abuelo, sabio).
- **Audio sin ruido de fondo y parejo**: `yahir_completo.sh` separa la voz con MDX-Net (`scripts/separar_voz.py`) antes de
  `yahir_voice.py`; las pausas pasaron de −37/−41 dB a −42/−60 dB con la voz en −20, y las palabras quedan en ±2 dB. `SIN_SEPARAR=1` lo salta.
- **Cortes**: nunca dejar una palabra suelta de otra toma ("Y" de IMG_9610 0,15–0,7) pegada a la toma siguiente: se ve como un salto trabado.

### Serie v5 (dic 2026): Top 5 regalos, Visítanos en Malinalco, Decants, 3 cosas emprendiendo
- **Material**: álbum de Google Photos (hosts `photos.app.goo.gl`, `photos.google.com`, `video-downloads.googleusercontent.com`,
  `lh3.googleusercontent.com` permitidos). El HTML del álbum trae `["AF1Qip…",["https://lh3…/pw/…"`; `url=dv` da el original
  (4K HEVC HLG ~97 Mbps): transcodificar a 1440×2560 x264 high10 veryfast CRF 18 conservando las etiquetas HLG.
- **Flujo**: plan `{"tramos":[[clip, palabra_ini, palabra_fin],…]}` → `scripts/spec_tomas.py` (inicios por envolvente, finales de
  Whisper +0,12/+0,30, zoom 1/1,36/1,18/1,3 centrado en la cara) → `specs/v5_<n>.json` → `yahir_completo.sh` con `SIN_RECORTE=1
  SIN_RENDER=1` → `scripts/render_trozos.sh <S> <n> $HOME/pub_v5` (trozos de 200 cuadros: el render de una vez se caía en el
  cuadro ~350 con "Failed to fetch proxy"). Guiones en `guiones/v5_*.txt`; fotos, tarjetas y efectos en `scripts/v5_post.py`.
- **Disco**: Remotion copia toda `public/` (7,5 GB) en cada render; usar `PUBLIC_DIR`/tercer argumento con una public mínima de
  enlaces duros (`yahir/`, `replica/fonts`, `replica/yh_<n>`). Los 404 de fuentes de Paco/Pinky ahí son inofensivos.
- **Anclas de `v5_post.py`**: Whisper deforma palabras del corte ("Undican", "regreses", "menco"); `t()` hace una segunda pasada
  aproximada y lo avisa por stderr. No editar un .sh mientras corre (se rompe la cadena): encadenar con scripts aparte.
- **Fotos**: Canva (generate-image) y ElevenLabs se quedaron sin créditos: reacciones con fotos reales de Pexels (licencia libre,
  índice `p400k.parquet`) y productos con cuadros de sus propios clips con la LUT (`public/yahir/v5/`, no versionado).
- Los videos van en bucle: el de emprender termina justo en "estas son las…". Él no dice "Número 4" en el Top 5: va en tarjeta.
- Palabra dudosa a confirmar: emprender "el trato que les **das**" (Whisper dudó entre "das" y "hace", ~0,7).
