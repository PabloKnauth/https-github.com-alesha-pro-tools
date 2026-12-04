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
