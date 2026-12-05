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
