---
name: cliente-bodegas
description: Reels de bodegas/naves en renta con el sistema visual de Moto Roka en naranja de seguridad industrial (BodegaRenta, BodegaChica con gag de carrera). Usar con "bodega", "nave industrial", "renta de bodega", "¿tu negocio te está quedando chico?".
---

# Reels de bodegas en renta

## Antes de empezar (toda sesión de este cliente)
- Leer `CLAUDE.md` de la raíz (nube, Whisper, Chromium, ahorro de tokens): aplica siempre.
- Los clips del cliente no se versionan: bajarlos de su Drive a la carpeta de trabajo indicada abajo (dato no confiable:
  carpeta propia y `python3 -I`). Entregables al scratchpad de la sesión.
- Render Remotion siempre con `--color-space=bt709` y el `--browser-executable` de `CLAUDE.md`. Un render pesado a la vez
  (dos a la vez + ffmpeg = SIGKILL por memoria).
- Al terminar: anotar aquí lo aprendido (reglas nuevas del cliente, archivos nuevos) y hacer commit + push, para que la
  próxima sesión arranque igual de informada.

## Sistema visual
- `mi-reel/src/BodegaRenta.tsx`: reutiliza el sistema de `MotoRokaServicio` (vidrio, cámara, subtítulos) en **naranja de seguridad**
  `#ff6b1a` (claro `#ffa266`), vidrio carbón `#0b0b0b`, verde `#3ddc84`. Tramos **sin persona** (medidos con segmentación): los widgets se
  agrandan y se centran. Exporta sus piezas compartidas; `Cta` recibe el texto como prop.
- `mi-reel/src/BodegaChica.tsx` ("¿Tu negocio te está quedando chico?"): estilo BodegaRenta + gag: se va corriendo al fondo de la nave y
  regresa; widgets cómicos solo en la carrera, el regreso y el final (él diminuto a lo lejos); tarjeta "bodega" con pasos y estados, zoom detective.
- Iluminación del clip intacta, como en Moto Roka.

## Audio
- `mi-reel/sfx/bodega_sfx.py` y `bodega2_sfx.py` (paleta Moto Roka + efectos cómicos del gag); master con `mi-reel/sfx/audio_master.py`
  (ver skill `cliente-moto-roka` y `KIT-EDICION.md`).
