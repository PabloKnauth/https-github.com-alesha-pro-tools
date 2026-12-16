# Notas para Claude

Repositorio de herramientas de edición de video. Ver `KIT-EDICION.md` para el kit instalado.

## Clientes y estilos: un skill por cliente (una sesión por cliente)

Cada cliente tiene su skill con TODAS sus reglas, archivos y flujo. **Al empezar a trabajar en un cliente, cargá su skill primero**
y, al terminar, anotá ahí lo aprendido y hacé commit + push (las sesiones no comparten memoria: solo el repo).

| Cliente / estilo | Skill | Plantilla / archivos clave |
|---|---|---|
| Moto Roka Fix & Shop (centro oficial Liqui Moly) | `cliente-moto-roka` | `MotoRokaServicio.tsx`, `MotoRokaCalidad.tsx`, `RegalosMotoRoka.tsx` |
| Bodegas en renta (sistema Moto Roka, naranja) | `cliente-bodegas` | `BodegaRenta.tsx`, `BodegaChica.tsx` |
| Pablo Knauth (marca personal) | `cliente-pablo-knauth` | `PabloKnauth.tsx`, `sfx/person_cutout.py` |
| Vestidos Pinky | `cliente-vestidos-pinky` | `PinkyAd.tsx`, `sfx/pinky_*.py` |
| Grupo Joyero | `cliente-grupo-joyero` | `GrupoJoyero.tsx`, `sfx/gj_*.py` |
| Joyería Paco Plata (PACO.925, 3D Blender + motion) | `cliente-paco-plata` | `PacoPlata.tsx`, `sfx/paco_*.py` |
| Yahir (gorras) | `cliente-yahir` | `YahirShop.tsx`, `sfx/yahir_*.py` |
| Grupo Garce (inmobiliaria) | `cliente-grupo-garce` | `Replica.tsx`, `GarceRitmo.tsx`, `clientes/grupo-garce/` |
| ROJU Consulting (prospección) | `captar-clientes-roju` | `prospectos/`, `kit-socio-roju/` |

Reglas comunes a todos: imagen y luz intactas salvo que el cliente pida otra cosa (iPhone HLG → LUT `mi-reel/sfx/luts/iphone_hlg2sdr.cube`,
nunca `tonemap=hable`); render con `--color-space=bt709`; no inventar datos, precios ni marcas; nombres propios en `initial_prompt` de
Whisper y preguntar al usuario las palabras dudosas (prob < 0,5); nada con copyright (música, personajes, logos ajenos).
**Efectos de sonido (pedido del usuario, dic 2026, para TODOS los videos):** solo de https://www.myinstants.com/es/index/es/
(biblioteca en `mi-reel/sfx/myinstants/` con `index.json` por clase: whoosh, pop, dinero…; agregar ahí los nuevos, recortados y
anotando la URL; descartar los de videojuegos/marcas/series). No sintetizar efectos ni usar los extraídos de referencias.
**Los subtítulos nunca tapan la cara** de quien habla (ver `clientes/grupo-garce/scripts/subir_claves.py`).
**Voz a cámara**: el usuario prefirió la voz original (solo `--limpiar-voz` ligero) a la desreverberada con `clientes/grupo-garce/scripts/voz_limpia.py`; usar esta solo si la piden.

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
