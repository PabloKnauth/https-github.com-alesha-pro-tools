---
name: cliente-paco-plata
description: Videos educativos animados de Joyería Paco Plata (PACO.925, plata .925 al mayoreo, joyeriapaco.com): piezas 3D en Blender (bpy/Cycles) + motion graphics en Remotion, v2: voz Kokoro femenina, música original FluidSynth, serie "El mundo de la plata". Usar con "Paco Plata", "Joyería Paco", "PACO.925", "joyeriapaco".
---

# Cliente: Joyería Paco Plata (PACO.925)

## Antes de empezar
- Leer `CLAUDE.md` de la raíz. Tarea y guiones en Notion (sitio `northern-diascia-05d.notion.site`, página JS:
  leer con `POST /api/v3/loadCachedPageChunkV2` `{"page":{"id":"<uuid>"},"limit":200,"cursor":{"stack":[]},"verticalColumns":false}`)
  y en el Google Doc "Guiones de contenido educativo con IA – Joyería Paco Plata" (conector Drive).
- Carpeta de entrega: Drive `1WWMkdjLg1zKxLgSiBUdLjeNw_ciur9s6` ("Videos editados"). Subir con la sesión resumable de
  Composio (`googledrive`) + `curl PUT` (el conector Drive corta en ~7 MB), igual que en `cliente-vestidos-pinky`.
- **Pedido del usuario (dic 2026): todo nativo y gratis, sin herramientas de pago** (nada de Higgsfield/ElevenLabs/Canva IA).
  Blender + motion graphics híbrido. v1 se entregó con ambas voces; **v2 (dic 2026): el cliente aprobó y pidió SOLO voz femenina**.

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

## v2 (correcciones del cliente, dic 2026) — USAR ESTA
Pedido: voz natural (no robótica), más dinamismo, identidad de marca constante, realismo de las piezas, ganchos de
pregunta/interacción, música y efectos, posicionamiento como especialistas. Aprobado el prototipo g1 tal cual.
1. **Voz** Kokoro ONNX (Apache-2.0, sin torch): venv `/root/.venvs/tts` (`kokoro-onnx soundfile`), modelo en
   `~/.cache/kokoro/` (GitHub releases thewh1teagle/kokoro-onnx `model-files-v1.0`). `lang="es-419"` (con "es" sale θ castellana).
   `python3 -I sfx/paco_voz.py guion.txt out --voz kokoro:ef_dora --speed 1.0 --pausa 0.3` (llama `sfx/paco_kokoro.py`).
2. **3D** `sfx/paco_blender2.py --pieza cadena|anillo|duo --toma acercar|orbita|macro|subir|fija [--oxido X --oxido-fin Y]
   --frames A B --n 60 --res 720 --samples 24 --out DIR` (~18 s/fotograma). Óxido realista (ruido + pointiness, rampa plata→
   dorado-café→café→negro azulado), piso negro brillante, mundo con banda de horizonte. Codificar con minterpolate a 30 fps,
   1080×1920 (`public/paco2/tomas/<toma>.mp4`, 4 s). Tomas hechas: A cadena negra acercar, B cadena limpia órbita,
   C cadena oxidándose, D anillo macro oxidándose, E dúo subir, F cadena limpia acercar, G anillo limpio órbita, H anillo limpio macro.
3. **Música** original `sfx/paco_musica.py out.wav --dur D --corte <inicio cierre> --seed N` (FluidSynth + FluidR3_GM MIT,
   92 BPM Re mayor, motivo de celesta). **Mezcla** `sfx/paco_mezcla.py props.json voz.wav musica.wav out.wav` (ducking, SFX, −14 LUFS).
4. **Escenas** `sfx/paco_specs2.py g1|g2|g3 voz.json paco2/voz/<v>.wav props.json`. Anclas `A(palabra, después_de)`:
   **siempre encadenadas en orden** ("por" está en "por qué", "te" en "aquí te…" → elementos a destiempo). Escenas ≤ 8 s.
5. **Plantilla** `src/PacoPlata2.tsx` (composición `PacoPlata2`): marco de marca (logo en tarjeta blanca, EP. n, barra
   dorada), bokeh dorado, subtítulos arriba (top 250), capítulo top 470, tarjetas abajo (≥1180). Elementos: gancho (contorno
   con `paintOrder: "stroke fill"`; sin eso las uniones de la fuente se ven encimadas), encuesta, serie, azufre, fórmula (sans:
   "Ag"), experto, factores, comparar, sello925, chat, tachado, próximo, cierre, consejo (g2), composición/dureza/usos (g3).
6. Render `paco2/tools/render.sh <id> salida.mp4` (tramos de 150, mudo, luego mux de la mezcla). Nombres
   `PacoPlata_v2_guionN_<tema>_voz_femenina.mp4`.

## v3 (dic 2026, editorial) — USAR ESTA
- Plantilla `mi-reel/src/PacoPlata3.tsx` + `sfx/paco_specs3.py <g> <voz.json> <voz.wav> <props.json>`; render por trozos
  con `sfx/paco3_render.sh <id> salida.mp4` (un render a la vez; borrar `chunks/<id>` antes de re-renderizar).
- Escenarios Blender `sfx/paco_blender3.py` (muro claro/oscuro con texto en profundidad: bg mp4 + `_fg.webm` con alfa;
  vitrina/galería). **Sin cabecera** (el cliente la rechazó): solo barra de progreso.
- **Logo vectorizado** (vtracer, sin fondo blanco): `public/paco/marca/logo_vector*.svg`; se superpone en Remotion sobre
  la vitrina vacía siguiendo el track proyectado (`--proyeccion json`) porque AgX de Blender lavaba sus colores.
- **Subtítulos**: sin `overflow:hidden` (recortaba palabras) y sombra suave; nada de contornos duros.
- **Transiciones**: 8 tipos (empuje, barrido, cortina, golpe, iris, subir, giro, corte) que ciclan solas, solape de 10 cuadros
  y deriva continua; el cliente pidió variedad y fluidez.
- **Fotos B/N reales** para llenar vacíos (manos con anillos, mujer con collar): marco crema o recorte, con resorte y Ken
  Burns. Fuente: Pexels (licencia libre comercial, sin atribución), localizadas con el índice público HF
  `jovianzm/Pexels-400k` y bajadas de images.pexels.com. **No usar Unsplash** (el usuario lo excluyó); Openverse,
  Commons y Burst bloquean esta IP. Tratamiento con `sfx/paco_fotos_bn.py` (curva S, grano, papel cálido, 4:5).
- Cuidar choques: tarjetas (consejo, dureza…) contra el número de capítulo grande (~y 1450-1600).

## v4 (dic 2026, correcciones: "que no se note IA") — USAR ESTA
- **Marca: "Paco 925"** (se pronuncia "Paco novecientos veinticinco"), nunca "Paco Plata" en guion/pantalla.
- Guiones nuevos en `clientes/paco-plata/v4/` (habla mexicana, pausas con "…", sin "número uno…", "alberca", "Además").
- **Voz (pedido explícito del usuario, excepción a "solo gratis")**: Higgsfield CLI, ElevenLabs v4 Turbo, voz preset
  **Isabella** (`80924413-1ea8-4e64-9719-e00b86796f05`), `--stability 0.3`, un bloque por guion
  (`higgsfield generate create elevenlabs_v4_turbo --dialogue @d.json --stability 0.3 --wait --json`; ~2–2.7 créditos c/u;
  `generate cost` con `--stability` se cuelga: estimar sin él). Resultado en `d8j0ntlcm91z4.cloudfront.net`.
- Imagen: fotos reales del catálogo (`https://joyeriapaco.com/products.json?limit=250&page=N`, 750 productos; acabado no
  viene en datos → elegir por foto). **Excluir piezas con marcas ajenas** (p. ej. aretes con logo MK, oso tipo Tous).
  Foto real antes/después de anillo oxidado enviada por el cliente. Menos 3D/efectos, sin fotos de banco, solo subtítulos
  + un dato por escena, música baja al explicar; pedir al cliente tomas reales con celular (manos, empaque, taller).
- **Flujo v4**: `sfx/paco4_alinear.py guion.txt voz.mp3 voz.json --display clientes/paco-plata/v4/display.json`
  (Whisper por palabra + difflib; NO pasar el guion entero como `initial_prompt`: Whisper se salta el inicio) →
  `sfx/paco4_specs.py g1|g2|g3 voz.json paco4/voz/<g>.wav props.json` (una escena por línea; anclas por palabra en forma
  escrita: ".925" se busca como "925") → `sfx/paco4_render.sh g1 <dir> salida.mp4` (música original 84 BPM, `--duck 14`).
  Plantilla `src/PacoPlata4.tsx`: mesa de madera Poly Haven `oak_veneer_01` con deriva de "cámara en mano", pieza recortada
  con sombra, foto del cliente impresa (foco antes/después/barrido), un dato en tarjeta crema, subtítulos top 1330, logo chico.
  Recortes: `sfx/pk_recorte.py --tol 14` (+ `--huecos 0.4` en pulseras/cadenas cerradas); si queda sombra blanca, `--tol 34`
  (solo en piezas sin placas lisas: en esclavas se come el brillo). Assets en `public/paco4/` (no versionado).

## v5 (dic 2026) — USAR ESTA (v4 "mesa de madera + recortes" fue RECHAZADA)
Pedido: base = v3 editorial, voz Isabella (Higgsfield, ver v4), modelo 3D idéntico a una pieza del catálogo, fotos con la
pieza completa, animación profesional.
- **3D**: Cadena Figaro Diamantada (3 eslabones cortos diamantados + 1 largo liso) en `sfx/paco_piezas.py` (`figaro()`),
  activada con `paco_blender3.py --figaro`. Tomas en el script de la sesión (`shots_f.sh`): F1_negra, F2_oxida, F3_clara,
  F4_clara_b, F5_oscura (muro + `--mascara`), G1_vitrina_figaro. 720p, 16 muestras ≈ 19 s/fotograma.
  OJO al reanudar: si ya existen los 60 .jpg el script salta la toma aunque falten máscaras → revisar `mask/` = 60.
- **Fotos de catálogo** `public/paco5/media/K_*.jpg` (4:5, pieza entera ~76 %, en marco, NO recortes) + foto real de la
  clienta antes/después (`K_cliente_*`).
- **Escenas** `sfx/paco_specs5.py g1|g2|g3 voz.json paco4/voz/<g>.wav props.json` (plantilla `PacoPlata3`, un elemento por
  escena, sin capítulos/encuestas). En escenas de "resiste/brillo" usar cadena clara, no la oxidada.
- **Post** `sfx/paco5_post.sh <dir>`: codifica tomas, recortes C_figaro_*, música, mezcla (`--duck 14 --musica-db -5`),
  render por trozos y mux; salta videos hechos y borra trozos/temporales (la cuota de disco se llena: limpiar `/tmp/remotion-*`).
