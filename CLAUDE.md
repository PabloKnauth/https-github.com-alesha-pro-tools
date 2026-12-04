# Notas para Claude

Repositorio de herramientas de edición de video. Ver `KIT-EDICION.md` para el kit instalado.

## Marcas y nombres del cliente

Verificá estos nombres antes de ponerlos en subtítulos o gráficos; Whisper los transcribe mal.

- **Moto Roka Fix & Shop**: el taller del cliente (logo azul en la camisa del personal).
  Whisper lo oye como "Motor Rock".
- **Liqui Moly**: marca alemana de aceites y aditivos. Moto Roka es *centro de servicio oficial
  Liqui Moly*. Whisper lo oye como "Likimori". **No** es QJ Motor, aunque el letrero de neón
  QJ MOTOR aparezca de fondo en el local: no deduzcas la marca por lo que se ve en el video.
- Otros: "balatas" (pastillas de freno), "llantas" (Whisper escribe "yantas").

### Marca personal Pablo Knauth (videos propios del usuario)

Estilo definido por el usuario con dos imágenes de referencia; respetalo en todos sus videos:
- Persona recortada **a color natural** (preferencia actual del usuario; el B/N de las referencias lo
  descartó) con **borde de papel crema** irregular y sombra suave: `mi-reel/sfx/person_cutout.py --color`
  + modelo `u2net_human_seg`. **Sin gafas** sobre la cara salvo que lo pida.
- No dibujar personajes con copyright (p. ej. el traje o las garras de Wolverine): usar versiones
  originales genéricas (antifaz dominó, torso musculoso de caricatura).
- Fondo de **ondas** naranja `#f0532d` / rosa `#f49ac1` / amarillo `#f7c12e` / rojo `#e8442a` con textura
  de papel; también acuarela sobre crema como alternativa.
- **Garabatos amarillos** (corona, estrellas), recortes de papel rasgado con cinta, letra **Permanent Marker**
  (títulos) y **Caveat** (notas). Animación "a mano" a 12 fps.
- Plantilla: `mi-reel/src/PabloKnauth.tsx`. Efectos de sonido de papelería: `mi-reel/sfx/pablo_sfx.py`.
- Whisper oye "Knauth" como "Klauth" y "Claude" como "Klauth"/"cloud"; "prompts, skills y guías" sale mal.
  Pasá esos términos en `initial_prompt` y confirmá con el usuario las frases dudosas.

### Vestidos Pinky (cliente: anuncios de ropa de mujer a mayoreo)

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

### Grupo Joyero (cliente: joyería de plata .925 al mayoreo, Taxco, Guerrero; tienda grupojoyero.mx)

Videos **sin rostro** (audio del cliente + tomas de producto del Drive). Plantilla `mi-reel/src/GrupoJoyero.tsx` + `sfx/gj_specs.py`
(alinea el texto del guion con Whisper y ancla cada widget a una palabra) + `sfx/gj_shots.py` (recorte 9:16 de las tomas).
- **Marca (de la tienda)**: negro cálido `#17150F`, crema `#F1EDE6`, dorado `#D9B860` (logo ≈ `#BF9F4D`); Fraunces (titulares) + Manrope.
  Logos en `public/gj/` (descargados de grupojoyero.mx). Widgets de vidrio oscuro con filo dorado; subtítulos en cápsula de vidrio.
- **Datos reales de la tienda** (no inventar): Anillos 129, Aretes 163, Collares y Cadenas 53, Pulseras y Esclavas 67, Dijes 18, Juegos ~14 modelos;
  descuentos 5 % desde $999, 8 % desde $10,000, 13 % desde $20,000; "Plata .925 a precio de mayoreo"; envíos a todo México (guion 5: también EE. UU. y Canadá).
- **Evitar en tomas/fotos**: marcas ajenas visibles (Pandora, Cartier, Van Cleef, Tous, Disney en fotos de producto; letrero "…ANDOR" al fondo de IMG_0366),
  textos quemados de TikTok, nombres personalizados en pulseras, y las tomas con la presentadora (el cliente pidió "faceoff").
- Descarga del Drive: `drive.usercontent.google.com/download?id=…&export=download&confirm=t`; listado con `search_files` (paginado).
- **Limpieza de voz** (`mi-reel/sfx/gj_voice.py`): NR moderada (`GJ_NR=0.5`; con 0.85 los consonantes se dañan), pausas reales por energía
  (pausa < 0,5 s → 0,12 s; larga → 0,26 s; sin respiraciones), quita muletillas/repeticiones, recorta el silencio inicial con el primer tiempo de Whisper
  (el video 2 conserva 1,3 s para la intro), EQ + compresión. **Whisper marca "huecos" falsos en pausas largas**: no cortes por tiempos de palabras.
  Parchar palabras con tomas de otra grabación solo si un A/B con Whisper mejora; las palabras mal dichas sin remedio se re-graban (lista al cliente).
- **Repeticiones** (frase dicha dos veces, p. ej. "Visita… Visita"): `gj_voice.py` transcribe cada tramo de voz por separado y quita el primer
  intento si se parece (por letras, ≥ 60 %) al inicio del siguiente. Whisper sobre el audio completo las fusiona y no se ven.
- **Efectos de voz** (`sfx/gj_vfx.py`): ecos estéreo en palabras clave de cierre, +1,5 dB en destacadas, reverb leve, filtro "llamada" en "celular";
  riser antes de la URL. Subtítulos y chips se ajustan al ancho real medido (margen 15 %) para no salirse del widget.
- Audios del cliente llegan a 0 dBFS y a veces con ruido de fondo (a2, a5 ≈ −32 dBFS): mezcla final a −14 LUFS / −1,2 dBTP (`gj_voice` + `mix.py`).

## Replicar estilo de una referencia (`.claude/skills/replicar-estilo`)

Para "que se vea igual que esta referencia": `analizar.py` (mide subtítulos, fuente, cámara, efectos y sonoridad; separa la voz con
MDX-Net para extraer los efectos limpios) → revisar `hojas/` con Read y corregir `estilo.json` → `aplicar.py --render` (plantilla
`mi-reel/src/Replica.tsx`, subtítulos detrás de la persona con `matte.py`) → `comparar.py` hasta que todo esté ✓.
Modelos en `~/.cache/replica/` (u2net_human_seg, Kim_Vocal_2 desde GitHub releases; Whisper small copiado ahí).
Las reglas de cada cliente de este archivo mandan sobre la referencia.

## Sesiones en la nube (claude.ai/code)

El contenedor tiene un proxy de red que bloquea algunos hosts. Lo que funciona:

- **Chromium**: no descargues navegadores. Remotion:
  `--browser-executable=/opt/pw-browsers/chromium_headless_shell-1243/chrome-headless-shell-linux64/chrome-headless-shell`.
  HyperFrames: `export PUPPETEER_EXECUTABLE_PATH=/opt/pw-browsers/chromium-1243/chrome-linux64/chrome`
  (verificá la versión con `ls /opt/pw-browsers`).
- **CDN dentro de Chrome**: el navegador de render no pasa por el proxy, así que los `<script src="https://cdn…">`
  fallan (p. ej. `SUB_TIMELINE_SCRIPT_FAILURE` con GSAP). Bajá el paquete con `npm pack <pkg>@<versión>`
  y referenciá el archivo local.
- **Whisper**: Hugging Face y openaipublic están bloqueados. `pip install faster-whisper` funciona;
  el modelo *small* (CTranslate2 int8) está en npm en cuatro partes:
  `npm pack @skillninja/shortmovie-telop-model-p0` … `-p3`, unir `model.bin.part0..3` en `model.bin`
  y comprobar contra `model.sha256`. Pasale el audio ya decodificado como array float32 de 16 kHz
  (la versión de PyAV instalada no acepta rutas de archivo).
- Los archivos que el usuario sube viven fuera del repo; los entregables van al scratchpad o a `films/`.

## Ahorro de tokens (aplica siempre)

- **Modelos:** la sesión usa `opusplan` (Opus al planear, Sonnet al ejecutar). Delega lo mecánico (buscar,
  listar, renombrar, resumir, convertir, verificar) al agente `rapido` (Haiku). Usa `revisor-final` (Opus) una
  sola vez, al final, en entregables para clientes o código que se despliega. Nunca Opus para tareas simples.
- **Lecturas:** lee solo las líneas necesarias (offset/limit, `grep -n`), no archivos enteros ni salidas largas;
  filtra con `head`/`tail`. No repitas lecturas de lo que ya está en la conversación.
- **Imágenes:** pide capturas recortadas a lo relevante; para revisar video usa mosaicos pequeños (scale 360).
- **Respuestas:** breves; sin resúmenes de lo ya dicho ni listas de opciones que no se van a usar.
- **Sesiones:** una sesión por tema. Si una conversación se alarga, sugiere `/compact` o abrir una nueva.
- **Graphify:** sin hooks automáticos; usa `/graphify` o `graphify query` solo para preguntas de código.

### Yahir (tienda de gorras; talking head)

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

### Grupo Garce (cliente: inmobiliaria en Querétaro; venta de propiedades)

- Nombre confirmado por el usuario: **Grupo Garce** (Whisper lo oye "Garse"). En los guiones la "luna" es la **lona** de VENTA.
- Estilo (referencias del cliente, recorridos de casas): tipografía de dos niveles — palabra suelta Poppins 300 con corte seco al centro,
  clave Poppins 700 ×2 y acento Playfair Display itálica; sin caja ni contorno, sombra suave. Ver `replicar-estilo` → "Casos aprendidos".
- Imagen intacta (solo LUT HLG→SDR). Quitar trabas/repeticiones cortando por tramos buenos; cambio de encuadre 1.08 en cada unión.
- `v1_1` (Casa Esencia) trae la burbuja de selfie grabada arriba a la derecha: para tomas limpias recortar `crop=777:1382:0:538`.
- **Zonas iluminadas** (pidió el usuario, como las referencias pero tenue): `zonas.py` en patio/sala/cochera/cocina al nombrarlas.
- Montajes con música: muchos efectos dinámicos y las mejores tomas (sin manos, sin sombra del camarógrafo); `GarceRitmo.tsx`.
- Música: pista original 117 BPM bajo la voz (−10 dB del p90); en montajes de puras imágenes, la canción que mande el cliente con cortes al pulso exacto.
