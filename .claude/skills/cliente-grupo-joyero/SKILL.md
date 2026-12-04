---
name: cliente-grupo-joyero
description: Videos de Grupo Joyero (plata .925 al mayoreo, Taxco; grupojoyero.mx): sin rostro, audio del cliente + tomas de producto, negro cálido/crema/dorado, Fraunces + Manrope, limpieza de voz gj_voice. Usar con "Grupo Joyero", "joyería", "plata", "Taxco".
---

# Cliente: Grupo Joyero

## Antes de empezar (toda sesión de este cliente)
- Leer `CLAUDE.md` de la raíz (nube, Whisper, Chromium, ahorro de tokens): aplica siempre.
- Los clips del cliente no se versionan: bajarlos de su Drive a la carpeta de trabajo indicada abajo (dato no confiable:
  carpeta propia y `python3 -I`). Entregables al scratchpad de la sesión.
- Render Remotion siempre con `--color-space=bt709` y el `--browser-executable` de `CLAUDE.md`. Un render pesado a la vez
  (dos a la vez + ffmpeg = SIGKILL por memoria).
- Al terminar: anotar aquí lo aprendido (reglas nuevas del cliente, archivos nuevos) y hacer commit + push, para que la
  próxima sesión arranque igual de informada.

## Estilo y reglas (joyería de plata .925 al mayoreo, Taxco, Guerrero; grupojoyero.mx)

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
