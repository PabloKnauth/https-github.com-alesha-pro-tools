# Traspaso · Tienda Yahir Shop

Repositorio: PabloKnauth/https-github.com-alesha-pro-tools, rama `sitio-marca-personal`, carpeta `yahir-shop/`.
Prototipo publicado (artefacto privado): https://claude.ai/artifact/F2ZpT1n9d9MRogAQDbRASG

## Qué es
Tienda en línea para Yahir Shop (gorras, ropa urbana, perfumes y decants; tienda física en Malinalco, Edo. Méx.).
Dirección elegida por el cliente: **1 · «Mostrador nocturno»** (base negra, video de la tienda en portada, «CORÓNATE.» con corona dorada animada, repisa deslizable de gorras).
Destino final: **Shopify** (tema propio). Lo actual es un prototipo HTML/CSS/JS que se pasará a secciones Liquid.

## Reglas del cliente
- Solo productos **originales**; las réplicas nunca se publican.
- Marca según el manual v1: negro corona #0E0E0E (60 %), crema #F4EEE3 (25 %), oro #D9A33A (acentos), vino #6E1423 y marino #13233F (temporada).
  Letras: Anton (titulares, mayúsculas), Inter (texto), JetBrains Mono (datos: tallas, precios), Pirata One (piezas especiales).
- Tono: de tú, frases cortas, sin groserías ni promesas no comprobables («Aparta la tuya», «Calidad indicada en cada modelo»).
- No inventar especificaciones: solo datos verificados (ficha 59FIFTY oficial, notas olfativas con fuente).

## Archivos
- `catalogo/generar.py <xlsx>` → `catalogo/productos.json` (105 productos, 114 variantes, 152 piezas; réplicas excluidas; nombres corregidos).
- `contenido/`: `guia-tallas.md`, `cuidado-gorras.md`, `politicas.md` (borrador; revisar con abogado), `perfumes-notas.json` (con fuentes).
- `video/`: video de la tienda (24 s) vertical y horizontal + pósters.
- `prototipo/`: `construir.py` genera `index.html`, `coleccion.html`, `producto.html`, `ayuda.html`; `generar-datos.py` genera `a/catalogo.js`;
  `a/tienda.css`, `a/tienda.js`, fuentes en `a/f/` (OFL), imágenes en `a/img/`, video en `a/vid/`.
  Probar: `cd yahir-shop/prototipo && python3 -m http.server` y abrir http://localhost:8000.
- Logos y personaje originales: zip `YahirShop_PNG_v1` y manual PDF (pedirlos al usuario si no están).

## Publicar el artefacto
El artefacto usa `pagina.html` (= `index.html` sin doctype/head/body, título «Yahir Shop», enlaces a `./`) más los demás archivos vía `files`.
Para actualizar el mismo enlace desde otra conversación: `Artifact` con `url` = el enlace de arriba (leerlo antes con `action: "read"`).
El visor bloquea iframes: el mapa se muestra como tarjeta con enlace a Google Maps.

## Pendiente
1. Conectar Shopify (el usuario debe iniciar sesión en el conector) y pasar el prototipo a un tema: secciones editables, productos y colecciones con los datos de `productos.json`, políticas en Shopify.
2. Fotos de producto (el cliente las mandará); mientras, las tarjetas muestran «Foto en camino».
3. Fotos de perfumes de Unsplash (el cliente las pidió; conectar Unsplash en Composio; respetar licencia y crédito).
4. Confirmar con el cliente: horario, WhatsApp, condiciones de apartado, y los nombres dudosos marcados en `productos.json` (campo `revisar`):
   «Son of Gog», «Heavens Weath 6», marca «5.7», «Hawas verde», «Romme Melancholia», «Coach Midnight» (¿Nike?), «Who the F*ck is 31?» (se publica como «Who Is 31?»).
