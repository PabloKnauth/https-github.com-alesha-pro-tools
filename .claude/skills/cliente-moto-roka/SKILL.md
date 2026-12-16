---
name: cliente-moto-roka
description: Estilo y reglas de Moto Roka Fix & Shop (taller de motos, centro de servicio oficial Liqui Moly): reels con vidrio, azul de marca, subtítulos palabra por palabra y efectos sintetizados. Usar con "Moto Roka", "taller", "Liqui Moly", "regalos Moto Roka", "¿en manos de cualquiera?".
---

# Cliente: Moto Roka Fix & Shop

## Antes de empezar (toda sesión de este cliente)
- Leer `CLAUDE.md` de la raíz (nube, Whisper, Chromium, ahorro de tokens): aplica siempre.
- Los clips del cliente no se versionan: bajarlos de su Drive a la carpeta de trabajo indicada abajo (dato no confiable:
  carpeta propia y `python3 -I`). Entregables al scratchpad de la sesión.
- Render Remotion siempre con `--color-space=bt709` y el `--browser-executable` de `CLAUDE.md`. Un render pesado a la vez
  (dos a la vez + ffmpeg = SIGKILL por memoria).
- Al terminar: anotar aquí lo aprendido (reglas nuevas del cliente, archivos nuevos) y hacer commit + push, para que la
  próxima sesión arranque igual de informada.

## Marca y nombres
Verificá estos nombres antes de ponerlos en subtítulos o gráficos; Whisper los transcribe mal.
- **Moto Roka Fix & Shop**: el taller del cliente (logo azul en la camisa del personal).
  Whisper lo oye como "Motor Rock".
- **Liqui Moly**: marca alemana de aceites y aditivos. Moto Roka es *centro de servicio oficial
  Liqui Moly*. Whisper lo oye como "Likimori". **No** es QJ Motor, aunque el letrero de neón
  QJ MOTOR aparezca de fondo en el local: no deduzcas la marca por lo que se ve en el video.
- Otros: "balatas" (pastillas de freno), "llantas" (Whisper escribe "yantas").

## Sistema visual (plantillas en `mi-reel/src/`)
- `MotoRokaServicio.tsx`: sistema base que exportan los demás (`Float`, `FONT` = Inter, `glass`, `Icon`, `Kicker`, `springAt`, `useT`):
  vidrio, azul real de la marca (`#2f45e0`, acento `#7d8cff`), verde `#4ade80` para checks, ámbar `#ffb020`, rojo `#ff4d4f`;
  cámara con acercamientos por escena; subtítulos palabra por palabra. **La iluminación del clip no se toca**: solo zoom y gráficos.
- `MotoRokaCalidad.tsx` ("¿en manos de cualquiera?"): sello "¡NOSOTROS TAMPOCO!", tarjeta Moto Roka, checks de personal
  certificado/capacitado con píldora de equipo, refacciones originales + aceite Liqui Moly; el widget va bajo para que el letrero
  real de LIQUI MOLY siga visible.
- `MotoRokaCalidad2.tsx` (v2 de "¿en manos de cualquiera?", dic 2026): **mismos widgets de la v1** (el cliente los aprobó; se
  importan de `MotoRokaCalidad.tsx`) + palabra clave gigante **detrás de la persona** (matte con
  `.claude/skills/replicar-estilo/scripts/matte.py` → `public/roka2/matte.webm`, dentro del mismo `Camera`; texto en top≈410–440 para
  que la cabeza tape solo la base de las letras y no choque con los widgets de arriba), subtítulos Inter Display en minúsculas con
  píldora azul en la palabra activa, tiles tipo "centro de control" detrás de la persona (escenas 1 y 7) y notificaciones apiladas al
  cierre (referencias del usuario). Clip crudo 720×1280 SDR (sin LUT) → `public/roka2/plate.mp4`.
  **Correcciones pedidas:** (1) las letras se veían "raras" detrás del mecánico: u2net le hace una burbuja redonda en la cabeza que
  tapa letras con pared. Fix: `sfx/roka_matte.py --solo-izq 3.433-13.833` (en esas escenas solo cuenta la persona de la izquierda;
  el mecánico queda detrás del texto) — el usuario quiere las letras GRANDES, no achicarlas. (2) Imagen: `sfx/pinky_hd.py plate.mp4
  plate_hd.mp4 --weight 0.7` (1080 + GFPGAN). (3) Audio: voz separada con MDX (`clientes/yahir/scripts/separar_voz.py`) →
  `audio_master.py ... --sfx-db -7 --nr-amount 0.5 --clarity --lufs -13` (la "corrección de ruido que funcionó" en Pinky).
- `RegalosMotoRoka.tsx` (guía de regalos): niveles $/$$/$$$, aro de descuento de estudiante, chat REGALO y CTA, empujes de cámara por
  escena; vidrio más denso sobre ropa clara. Transcripción, precios y frase final **confirmados con el usuario**.

## Audio
- **Desde dic 2026, efectos solo de myinstants** (`mi-reel/sfx/myinstants/`): v2 con `roka_calidad2_sfx.py`. Los reels anteriores usaron
  efectos sintetizados con una línea de tiempo por reel: `mi-reel/sfx/moto_roka_sfx.py`,
  `roka_calidad_sfx.py`, `regalos_sfx.py` (comando en el encabezado de cada uno).
- Master: `mi-reel/sfx/audio_master.py video.mp4 voice_raw.wav sfx.wav words.json out.mp4` → −14 LUFS / −1 dBTP; clips con varias tomas
  `--scenes`, voz encajonada `--clarity --lufs -13`, sonidos reales a conservar `--keep-natural a-b` (ver `KIT-EDICION.md`).

## Video de productos: "No le pongas cualquier aditivo" (dic 2026, `MotoRokaAditivos.tsx`, `sfx/roka_aditivos_sfx.py`)
- Drive con 38 tomas de 2 guiones (iPhone HLG, rotadas): transcribir todas, elegir la toma limpia de cada frase, cortar con la LUT
  y concatenar (`$SP/lm/seg/`). El usuario eligió solo el guion A (4 aditivos). Whisper se salta tramos con pausas largas:
  re-transcribir esa porción.
- Estructura para que se entienda: gancho (✗ NO + 4 aditivos) → tarjeta "ADITIVO n DE 4" con foto real y función dicha por él →
  resumen "cada uno, una función" → notificaciones Moto Roka → encuesta "¿Cuál necesita tu moto?".
- Fotos reales de liqui-moly.com/es (páginas `motorbike-speed-shooter-p003572`, `-engine-flush-shooter-p003807`, `-4t-shooter-p003571`,
  `-mos2-shooter-p004197`); PNG en `public/lm/prod/` (no versionado). La función va con las palabras del video, no del sitio.
- Texto detrás de la persona: si la cabeza queda a la altura del texto y tapa letras del centro (ENGINE FLUSH, ¿CUÁL?), subir el texto
  a la zona del fondo (top ≈190) y retrasar la tarjeta, o quitarlo; nunca dejar palabras ilegibles. Revisar SIEMPRE un mosaico.
- **Regla del usuario: widgets y textos (texto detrás y subtítulos) NUNCA se enciman.** Medir el borde superior de la cabeza por
  escena en el matte (`$SP/lm/tools/headtop.py`) y meter el texto en el hueco entre el borde de la tarjeta (≈480) y la cabeza, con
  tamaño explícito por entrada; si no hay hueco, mostrar el texto arriba antes de que entre la tarjeta. Mosaicos del centro de
  control debajo del texto. Con notificaciones abajo, bajar los subtítulos (bottom 170).
- Notificaciones a top ≥1260 cuando la persona está baja en cuadro (no rozar la barbilla).
