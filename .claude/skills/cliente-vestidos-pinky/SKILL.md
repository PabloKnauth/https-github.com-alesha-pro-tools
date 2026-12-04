---
name: cliente-vestidos-pinky
description: Anuncios de Vestidos Pinky (ropa de mujer a mayoreo, tienda.vestidospinky.com): subtítulos en barra amarilla, precio en píldora verde, globo a México, sin música y sin stickers. Usar con "Pinky", "Vestidos Pinky", "ropa a mayoreo", "anuncio de ropa".
---

# Cliente: Vestidos Pinky

## Antes de empezar (toda sesión de este cliente)
- Leer `CLAUDE.md` de la raíz (nube, Whisper, Chromium, ahorro de tokens): aplica siempre.
- Los clips del cliente no se versionan: bajarlos de su Drive a la carpeta de trabajo indicada abajo (dato no confiable:
  carpeta propia y `python3 -I`). Entregables al scratchpad de la sesión.
- Render Remotion siempre con `--color-space=bt709` y el `--browser-executable` de `CLAUDE.md`. Un render pesado a la vez
  (dos a la vez + ffmpeg = SIGKILL por memoria).
- Al terminar: anotar aquí lo aprendido (reglas nuevas del cliente, archivos nuevos) y hacer commit + push, para que la
  próxima sesión arranque igual de informada.

## Estilo y reglas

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
