---
name: cliente-pablo-knauth
description: Marca personal de Pablo Knauth (videos propios del usuario): recorte a color con borde de papel crema, ondas naranja/rosa/amarillo, garabatos amarillos, Permanent Marker + Caveat, animación a 12 fps. Usar con "mi video", "marca personal", "Pablo Knauth", "estilo papel".
---

# Marca personal Pablo Knauth

## Antes de empezar (toda sesión de este cliente)
- Leer `CLAUDE.md` de la raíz (nube, Whisper, Chromium, ahorro de tokens): aplica siempre.
- Los clips del cliente no se versionan: bajarlos de su Drive a la carpeta de trabajo indicada abajo (dato no confiable:
  carpeta propia y `python3 -I`). Entregables al scratchpad de la sesión.
- Render Remotion siempre con `--color-space=bt709` y el `--browser-executable` de `CLAUDE.md`. Un render pesado a la vez
  (dos a la vez + ffmpeg = SIGKILL por memoria).
- Al terminar: anotar aquí lo aprendido (reglas nuevas del cliente, archivos nuevos) y hacer commit + push, para que la
  próxima sesión arranque igual de informada.

## Estilo (videos propios del usuario)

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

## Serie viral 3D (dic 2026, en definición)
Pablo quiere videos virales para su canal con productos de Mercado Libre (links de afiliado) y datos en tendencia. Referencias
analizadas (4 grabaciones de Reels, 26–73 s; transcripciones y hojas en el scratchpad `refs_pk/`, no versionadas):
- **Fórmula A, "producto absurdo"** (2 refs, 26–29 s, ~205 palabras/min): consejo de pareja ("Si tu novio…, lo recomendable es…")
  → "y no agarrar un [producto] con [5–8 especificaciones de la ficha, una por plano de ~1 s con etiqueta tipo HUD: 32 cm, 3,6 kg,
  110 000 rpm]" → uso absurdo/slapstick → remate fijo "Ya que si no, te quedas sin novio" → CTA (mándaselo a tu amiga / link del perfil).
- **Fórmula B, "pueblo absurdo"** (2 refs, 37–73 s): "¡Pueblo! / En esta ciudad…" + regla imposible → estribillo que se repite con
  personajes que escalan (panadero, alcalde, novios, perro) → misterio o antagonista → giro y final abierto en bucle.
- Personajes 3D estilo juguete/arcilla o de bloques genéricos (no copiar Roblox ni otras marcas), subtítulo de una palabra al centro
  (blanco/amarillo con contorno negro), corte cada 1–1,5 s.

### Flujo gratuito probado (freidora Oster, dic 2026)
1. `mi-reel/sfx/pk_toy3d.py --plano clientes/pablo-knauth/viral/<prod>/plano.json --outdir <dir> --res 1080 --samples 24`
   (Cycles CPU ≈ 4–5 min por pose; probar antes con `--res 360 --samples 10`). Tomas con `"isla": true` ponen una isla de cocina;
   `fr.pos/rot` mueve el producto; personajes con `pos/rot` (miran hacia (sinθ, −cosθ)). Sin logos de marca en el 3D.
2. Voz: `paco_voz.py guion_hablado.txt <out> --voz kokoro:ef_dora --speed 1.15 --pausa 0.08 --display display.json`
   (guion escrito como se pronuncia: "Dáimond Fors", "Óster"; `display.json` lo devuelve a "DiamondForce", "4 litros").
3. `pk_viral_props.py montaje.json voz.json voz.wav <poses> <out>` → props + mezcla (efectos solo myinstants); en montaje.json
   los enteros son índices de palabra y los decimales segundos. Render `PKViral` con bt709 y unir audio.
- Datos del producto: solo de las capturas del anuncio que manda el usuario (Mercado Libre bloquea bots).

### v2 (feedback: voz más natural, más movimiento) — APROBAR ESTE MODO POR DEFECTO
- **Voz**: sintetizar frases COMPLETAS (no cortar por comas: suena entrecortado), Kokoro `ef_dora` a velocidad 1.1, `--pausa 0.25`;
  `guion_hablado.txt` en palabras habladas + `display.json` (`paco_voz.py --display`) para mostrar cifras escritas.
- **Animación real a 12 fps**: `PK_BOUNCES=4 pk_toy3d.py --plano … --anim montaje.json --voz voz.json --res 720 --samples 8`
  (≈11 s/cuadro, ~400 cuadros ≈ 75 min; reanuda si se corta). `pk_anim.py`: claves `"k":[{"t":0..1, ella/el/fr/cam}]` por toma,
  cámara automática (`mov`, `orbita`), vida idle (respira, balanceo, parpadeo, `flap` de boca, `tiembla`, `salta`).
  `montaje.json` con `"fps_seq": 12` → Remotion reproduce las secuencias escaladas a 1080.
- Máster: medir la mezcla tras mux y compensar ganancia + `alimiter=limit=0.8:level=false` (≈ −14,7 LUFS, pico −1,4 dBTP).

### Plantilla RÁPIDA (dic 2026) — para volumen (varios videos al día)
- `pk_rapido.py producto.json --lib <lib> --out <dir>`: voz → montaje automático por palabras → props → Remotion → −14 LUFS,
  ≈2 min por video + voz. Reutiliza la biblioteca (`clientes/pablo-knauth/viral/_lib/LEEME.md`) y pega la FOTO REAL del producto
  recortada (`pk_recorte.py`, fondo blanco) anclada a la isla de la cocina (`"ancla"` en pk_toy3d → `.ancla.json`), con sombra,
  brillo y movimiento (`entra`, `giro`, `flota`, `zoom`). Ejemplo: `clientes/pablo-knauth/viral/r_freidora/producto.json`.
- La biblioteca vive en el scratchpad (no se versiona): si se pierde, regenerarla (≈45 min) o pedir respaldo en Drive.
- Datos de productos: API oficial de Mercado Libre con la app "PK Tendencias" del usuario (client_credentials; en validación
  al 23 dic 2026). La página web de ML pide login desde la nube; no usar scraping.
