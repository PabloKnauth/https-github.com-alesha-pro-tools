---
name: cliente-paco-plata
description: Videos educativos animados de Joyería Paco Plata (PACO.925, plata .925 al mayoreo, joyeriapaco.com): piezas 3D en Blender (bpy/Cycles) + motion graphics en Remotion, voz gratuita Piper femenina y masculina, serie "El mundo de la plata". Usar con "Paco Plata", "Joyería Paco", "PACO.925", "joyeriapaco".
---

# Cliente: Joyería Paco Plata (PACO.925)

## Antes de empezar
- Leer `CLAUDE.md` de la raíz. Tarea y guiones en Notion (sitio `northern-diascia-05d.notion.site`, página JS:
  leer con `POST /api/v3/loadCachedPageChunkV2` `{"page":{"id":"<uuid>"},"limit":200,"cursor":{"stack":[]},"verticalColumns":false}`)
  y en el Google Doc "Guiones de contenido educativo con IA – Joyería Paco Plata" (conector Drive).
- Carpeta de entrega: Drive `1WWMkdjLg1zKxLgSiBUdLjeNw_ciur9s6` ("Videos editados"). Subir con la sesión resumable de
  Composio (`googledrive`) + `curl PUT` (el conector Drive corta en ~7 MB), igual que en `cliente-vestidos-pinky`.
- **Pedido del usuario (dic 2026): todo nativo y gratis, sin herramientas de pago** (nada de Higgsfield/ElevenLabs/Canva IA).
  Blender + motion graphics híbrido. Entregar **ambas voces** (femenina y masculina) por guion.

## Marca (joyeriapaco.com, Shopify; hosts `joyeriapaco.com` permitidos en el entorno)
- Logo PACO.925 JOYERÍA (martillo, anillo dorado con diamante azul, pinzas; serif negra, líneas doradas). JPG con fondo
  blanco → en fondos oscuros va **sobre tarjeta blanca** (`public/paco/marca/logo.jpg`); el recorte por color pierde el texto negro.
- Colores: negro/blanco + dorado (#bfa805 en la web; usamos #d4af37/#f3d97a). Web: Montserrat/Poppins. Títulos: Cinzel (OFL).
- Fotos reales de categorías (Cadenas, Collares, Aretes, Pulseras) en `public/paco/marca/cat_*.jpg` (plata sobre mármol).
- Guion: **no recomendar métodos de limpieza** hasta que Paco Plata lo valide (no mostrar paño ni productos concretos).
- La referencia del usuario (reel de *otra* joyería, Joyería Balbuena) solo marca el estilo: cadena 3D al centro, medidor
  de BRILLO, capítulos numerados en píldora, etiquetas abajo, subtítulos arriba. No copiar su texto, marca ni colores café/amarillo.

## Flujo (archivos)
1. **3D** `mi-reel/sfx/paco_blender.py` (bpy 5.3 de PyPI, `pip install bpy`; Cycles CPU, film transparente):
   `--pieza cadena|anillo|lingote --estado limpia|negra --modo vaiven|giro --nframes 150 --frames A B --res 1080 --samples 24-40`.
   Salida PNG RGBA a `public/paco/3d/<pieza>_<estado>/NNNN.png` (no versionado). La oxidación = misma pieza/cámara en
   material negro → Remotion funde por opacidad (la joya no cambia de forma entre tomas: requisito de la tarea).
   ~10–15 s/fotograma a 1080 con 4 CPU; no correr Whisper a la vez (lo duplica).
   Lecciones: `transform_apply` aplica también posición/rotación por defecto → usar `location=False, rotation=False`;
   el metal necesita mundo con **banda clara de horizonte** (ColorRamp sobre Generated Z) + softboxes emisivos;
   caras planas (dije de corazón) reflejan oscuro → se quitó el dije (`--dije` lo reactiva); el anillo lleva "925"
   grabado (booleano de texto) en la cara exterior y va en vaivén ±30° para que el sello siempre se vea.
2. **Voz** `mi-reel/sfx/paco_voz.py guion.txt base --voz es_MX-claude-high|es_MX-ald-medium` (Piper, `pip install piper-tts`;
   voces de huggingface `rhasspy/piper-voices`, requiere host `us.aws.cdn.hf.co`). Sintetiza **frase por frase** (límites
   exactos) y alinea palabras con Whisper por clip corto (en el audio completo Whisper inventaba la primera frase).
   Formas habladas → escritas: pe hache→pH, novecientos veinticinco→.925, 92.5 %, 7.5 %, 100 %, joyeriapaco.com.
   Velocidad `--speed 0.8` (los guiones literales dan 52–60 s; el brief estimaba 35–50).
3. **Escenas** `mi-reel/sfx/paco_specs.py g1|g2|g3 voz.json paco/voz/<v>.wav props.json`: anclas por palabra, sirven para ambas voces.
4. **Plantilla** `mi-reel/src/PacoPlata.tsx` (composición `PacoPlata`): fondo de estudio negro con bokeh plateado,
   pieza 3D flotando, medidor de brillo, capítulos (píldora negra + borde dorado), subtítulos arriba (activa en blanco
   grueso, claves en dorado), widgets SVG propios (partículas de azufre "S", iconos pH/sudor/humedad/perfume/cosméticos,
   sello tachado, moneda .925, barra 92.5 % plata / 7.5 % cobre, plata pura se dobla vs .925 resiste, tarjetas de consejo,
   fotos de productos), destello metálico en cada frase, cierre con logo + web + SÍGUENOS. SFX de `public/paco/sfx/` (myinstants).
5. Render por tramos de 300 + concat + `loudnorm` −14 LUFS (script de referencia en la sesión: `paco/tools/render.sh`).
   Nombres: `PacoPlata_guionN_<tema>_voz_femenina|masculina.mp4`.

## Pendiente / decisiones
- Música: el guion pide instrumental moderna baja; la regla del repo prohíbe música con copyright → se entregó sin música.
