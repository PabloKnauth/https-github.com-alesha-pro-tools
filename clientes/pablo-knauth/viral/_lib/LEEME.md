# Biblioteca de la plantilla rápida (pk_rapido.py)

Tomas animadas a 12 fps (720×1280) que se reutilizan en TODOS los productos; por producto solo cambian voz, fotos y datos.

1. Render (una vez, ≈45 min, reanudable; usar `timeout` largo en segundo plano):
   `cd mi-reel/sfx && PK_BOUNCES=4 python3 pk_toy3d.py --plano ../../clientes/pablo-knauth/viral/_lib/plano.json --anim ../../clientes/pablo-knauth/viral/_lib/montaje.json --voz ../../clientes/pablo-knauth/viral/_lib/voz_vacia.json --outdir <anim_lib> --res 720 --samples 8`
   (lib_ancha, lib_isla, lib_isla2, lib_gag, lib_confiesa; las de isla/gag/confiesa escriben `.ancla.json` = dónde va el producto)
2. Las tomas de personajes hablando (lib_el, lib_ella, lib_mira, lib_triste) salen del render --anim de `../freidora`.
3. Armar: `python3 -I pk_lib.py <lib> <anim_lib> <anim_freidora>`
4. Por producto: `pk_recorte.py foto.jpg foto_cut.png` (fotos de fondo blanco) y
   `python3 -I pk_rapido.py ../../clientes/pablo-knauth/viral/<id>/producto.json --lib <lib> --out <dir>` (≈2 min + voz).

**Respaldo (23 dic 2026):** Drive del usuario, carpeta privada "Respaldo PK - Biblioteca plantilla rápida (privado)"
(id `1qppkhI1wpZYJbFl3Kldh8rz6hPzEZOwt`), archivo `pk_biblioteca_rapida.tar` (id `1FqsesoyjK9lgk1vcFMxV7zZzNEGJiipt`, md5
2dec363fcdf889438645b1f7b50bab9e) = carpeta `pk_libr` ya armada (pasos 1–3). Bajar y `tar -xf` en vez de re-renderizar.
