"""Arma las páginas del prototipo (encabezado y pie compartidos). Uso: python3 prototipo/construir.py"""
import pathlib
R = pathlib.Path(__file__).parent
IG, TT, FB = "https://www.instagram.com/yahirshop.mx", "https://www.tiktok.com/@yahiraguacate", "https://www.facebook.com/share/1D1S6yiKu5/"
MAPA = "https://maps.app.goo.gl/YgAVzCavMT9m6ZiF7"
def ic(d, extra=""): return f'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"{extra}>{d}</svg>'
I = {
 "buscar": ic('<circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/>'),
 "bolsa": ic('<path d="M6 7h12l1 13H5L6 7z"/><path d="M9 7a3 3 0 0 1 6 0"/>'),
 "menu": ic('<path d="M4 7h16M4 12h16M4 17h16"/>'),
 "flecha": ic('<path d="M5 12h14M13 6l6 6-6 6"/>'),
 "atras": ic('<path d="M19 12H5M11 6l-6 6 6 6"/>'),
 "ig": ic('<rect x="3" y="3" width="18" height="18" rx="5"/><circle cx="12" cy="12" r="4"/><circle cx="17.5" cy="6.5" r=".6" fill="currentColor"/>'),
 "tt": ic('<path d="M14 3v11.5a3.5 3.5 0 1 1-3.5-3.5"/><path d="M14 3c.5 2.6 2.4 4.4 5 4.6"/>'),
 "fb": ic('<path d="M14 21v-8h3l.5-3.5H14V7.6c0-1 .4-1.6 1.7-1.6H18V3a20 20 0 0 0-2.7-.2C12.6 2.8 11 4.4 11 7.2v2.3H8V13h3v8"/>'),
 "pin": ic('<path d="M12 21s-7-6.2-7-11.5a7 7 0 0 1 14 0C19 14.8 12 21 12 21z"/><circle cx="12" cy="9.5" r="2.5"/>'),
}
CUIDADO = [
 ('<rect x="4" y="3" width="16" height="18" rx="2"/><circle cx="12" cy="13" r="4.5"/><path d="M4 7h16M3 3l18 18"/>', "Sin lavadora ni secadora", "El tambor y el calor deforman la corona y la visera."),
 ('<path d="M4 20 14 10M14 10l3-3 3 3-3 3z"/><path d="M6 14l4 4"/>', "Cepillo suave", "Quita el polvo de arriba hacia abajo, con cerdas suaves."),
 ('<path d="M12 3s6 6.6 6 11a6 6 0 0 1-12 0c0-4.4 6-11 6-11z"/>', "Agua fría y jabón neutro", "Solo en la mancha, con paño o cepillo. Sin cloro."),
 ('<path d="M12 3v2M12 19v2M5 12H3M21 12h-2"/><circle cx="12" cy="12" r="4"/><path d="M3 3l18 18"/>', "Seca a la sombra", "Al aire, sobre una toalla enrollada para que no pierda la forma."),
 ('<path d="M4 15c3-6 13-6 16 0"/><path d="M8 11l1-4h6l1 4"/>', "Cuida bordados y pedrería", "Limpia alrededor, sin tallar encima."),
 ('<path d="M3 17h18M5 17V9l7-4 7 4v8"/>', "Guárdala en repisa", "Sin aplastarla ni apilar peso encima."),
 ('<rect x="3" y="11" width="18" height="6" rx="2"/><path d="M7 11l2-4h6l2 4M3 3l18 18"/>', "Nunca en el tablero", "El calor del coche la deforma y destiñe."),
 ('<path d="M4 12h16M4 12l3-3M4 12l3 3M20 12l-3-3M20 12l-3 3"/>', "No la estires", "Una 59FIFTY no «da» talla: mejor pide la tuya."),
]
CORONA_H1 = '<svg class="corona" viewBox="0 0 120 80" aria-hidden="true"><path class="relleno" d="M8 72 14 14l26 30L60 6l20 38 26-30 6 58z"/><path d="M8 72 14 14l26 30L60 6l20 38 26-30 6 58z"/></svg>'

def cabeza(titulo, desc, actual=""):
    def a(h, t): return f'<a href="{h}"{" aria-current=\"page\"" if actual == h else ""}>{t}</a>'
    return f'''<!doctype html><html lang="es-MX"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{titulo}</title><meta name="description" content="{desc}"><meta name="theme-color" content="#0e0e0e">
<link rel="icon" href="a/img/favicon.png"><link rel="apple-touch-icon" href="a/img/icono-180.png">
<link rel="preload" href="a/f/anton.woff2" as="font" type="font/woff2" crossorigin><link rel="stylesheet" href="a/tienda.css"></head>
<body>
<a class="oculto" href="#contenido">Saltar al contenido</a>
<div class="aviso" role="note"><div class="aviso__cinta" aria-hidden="true">{"".join(f"<span>{t}</span>" for t in ["Envíos a todo México", "Recoge gratis en Malinalco", "Solo originales", "Llegó el drop", "Calidad indicada en cada modelo"] * 4)}</div><span class="oculto">Envíos a todo México. Recoge gratis en Malinalco. Solo originales.</span></div>
<header class="cabecera"><div class="envoltura cabecera__fila">
  <a class="cabecera__logo" href="index.html" aria-label="Yahir Shop, inicio"><img src="a/img/logo-h-negativo.webp" alt="Yahir Shop" width="190" height="44"></a>
  <nav class="menu" aria-label="Principal">{a("coleccion.html?tipo=Gorra", "Gorras")}{a("coleccion.html?tipo=Ropa", "Ropa")}{a("coleccion.html?tipo=Perfume", "Perfumes y decants")}{a("ayuda.html#tallas", "Guía de tallas")}{a("index.html#visita", "Tienda")}</nav>
  <div class="acciones"><a class="icono" href="coleccion.html" aria-label="Buscar">{I["buscar"]}</a><a class="icono" href="#" aria-label="Carrito, 0 productos">{I["bolsa"]}<span class="cuenta">0</span></a><a class="icono solo-movil" href="coleccion.html" aria-label="Menú">{I["menu"]}</a></div>
</div></header>
<main id="contenido">'''

PIE = f'''</main>
<footer class="pie"><div class="envoltura">
  <div class="pie__cierre revela"><img src="a/img/sello-oro.webp" alt="" width="160" height="160"><h2>Pásate por la tienda.<br><em>Corónate.</em></h2></div>
  <div class="pie__cols">
    <div><h3>Tienda</h3><ul><li><a href="coleccion.html?tipo=Gorra">Gorras</a></li><li><a href="coleccion.html?tipo=Ropa">Ropa</a></li><li><a href="coleccion.html?tipo=Perfume">Perfumes y decants</a></li><li><a href="coleccion.html">Todo</a></li></ul></div>
    <div><h3>Ayuda</h3><ul><li><a href="ayuda.html#tallas">Guía de tallas</a></li><li><a href="ayuda.html#cuidado">Cómo cuidar tu gorra</a></li><li><a href="ayuda.html#envios">Envíos</a></li><li><a href="ayuda.html#cambios">Cambios y devoluciones</a></li></ul></div>
    <div><h3>Visítanos</h3><ul><li><a href="{MAPA}" target="_blank" rel="noopener">Malinalco, Estado de México</a></li><li><a href="{MAPA}" target="_blank" rel="noopener">Cómo llegar</a></li></ul></div>
    <div><h3>Síguenos</h3><div class="redes"><a href="{IG}" target="_blank" rel="noopener" aria-label="Instagram">{I["ig"]}</a><a href="{TT}" target="_blank" rel="noopener" aria-label="TikTok">{I["tt"]}</a><a href="{FB}" target="_blank" rel="noopener" aria-label="Facebook">{I["fb"]}</a></div></div>
  </div>
  <div class="pie__legal"><span>© 2026 Yahir Shop · Gorras · Malinalco</span><span><a href="ayuda.html#politicas">Políticas de compra</a> · <a href="ayuda.html#privacidad">Privacidad</a></span></div>
</div></footer>
<script src="a/catalogo.js"></script><script src="a/tienda.js"></script></body></html>'''

TABLA = "".join(f'<tr data-talla="{t}"><td>{t}</td><td>{cm} cm</td></tr>' for t, cm in [("7", "55.8"), ("7 1/8", "56.8"), ("7 1/4", "57.7"), ("7 3/8", "58.7"), ("7 1/2", "59.6"), ("7 5/8", "60.6"), ("7 3/4", "61.5")])
SECCION_TALLAS = f'''<section class="seccion crema" id="tallas" aria-labelledby="t-tallas"><div class="envoltura tallas">
  <div class="revela"><p class="dato">Guía de tallas</p><h2 id="t-tallas">Encuentra tu talla en 10 segundos</h2>
    <p class="texto-sec" style="margin:1rem 0 1.8rem">Las ajustables le quedan a casi todos. Las 59FIFTY son cerradas: ahí la talla tiene que ser exacta.</p>
    <table class="tabla"><thead><tr><th>Talla 59FIFTY</th><th>Contorno de cabeza</th></tr></thead><tbody>{TABLA}</tbody></table>
    <p class="texto-sec" style="margin-top:1rem;font-size:.85rem">Tabla oficial de New Era. Si quedas entre dos tallas, elige la mayor.</p></div>
  <div class="medidor revela" style="--d:.1s"><label for="cm">¿Cuánto mide tu cabeza?<span class="campo"><input id="cm" inputmode="decimal" placeholder="57.5" autocomplete="off"><span>cm</span></span></label>
    <div class="medidor__res" id="medidor-res" aria-live="polite"></div>
    <ol class="pasos-medir"><li>Rodea tu cabeza con una cinta métrica, 1 cm arriba de cejas y orejas.</li><li>Pásala por la parte más ancha de atrás, firme pero sin apretar.</li><li>Escribe los centímetros aquí arriba.</li></ol></div>
</div></section>'''
SECCION_CUIDADO = '<section class="seccion" id="cuidado" aria-labelledby="t-cuidado"><div class="envoltura"><div class="seccion__cab revela"><div><p class="dato">Cuidado</p><h2 id="t-cuidado">Cómo cuidar tu gorra</h2><p class="texto-sec">Bien cuidada te dura años y conserva su forma.</p></div></div><ul class="cuidado cuidado-lista">' + "".join(f'<li class="revela" style="--d:{i*0.04:.2f}s">{ic(d)}<b>{t}</b><p>{p}</p></li>' for i, (d, t, p) in enumerate(CUIDADO)) + "</ul></div></section>"

INDEX = cabeza("Yahir Shop · Gorras y estilo urbano en Malinalco", "Gorras originales, ropa urbana, perfumes y decants. Envíos a todo México y tienda en Malinalco.", "index.html") + f'''
<section class="portada" aria-labelledby="t-portada">
  <video autoplay muted loop playsinline preload="metadata" poster="a/vid/poster-h.webp" aria-hidden="true"><source src="a/vid/tienda-v.mp4" media="(max-width: 700px)" type="video/mp4"><source src="a/vid/tienda-h.mp4" type="video/mp4"></video>
  <div class="portada__datos"><span class="dato">Malinalco · Edo. Méx.</span><span class="dato">18.9517° N · 99.4955° O</span></div>
  <div class="portada__texto">
    <h1 id="t-portada" data-partir><span class="linea">Corónate.</span>{CORONA_H1}</h1>
    <div class="portada__sub"><p>Gorras originales, ropa urbana y perfumes. Calidad indicada en cada modelo.</p>
      <a class="boton" href="coleccion.html?tipo=Gorra">Ver gorras {I["flecha"]}</a><a class="boton contorno" href="#visita">Visita la tienda</a></div>
  </div>
</section>

<section class="seccion" aria-labelledby="t-repisa"><div class="envoltura seccion__cab revela">
  <div><p class="dato">La repisa</p><h2 id="t-repisa">Llegó el drop</h2><p class="texto-sec">Las piezas más buscadas del mostrador. Muchas son únicas: aparta la tuya.</p></div>
  <div class="repisa__flechas"><button class="flecha" type="button" data-mover="-1" aria-label="Anteriores">{I["atras"]}</button><button class="flecha" type="button" data-mover="1" aria-label="Siguientes">{I["flecha"]}</button></div>
</div><div class="repisa"><div class="repisa__pista" data-repisa="Gorra" data-max="14" aria-label="Gorras destacadas"></div></div>
<div class="envoltura"><a class="enlace" href="coleccion.html?tipo=Gorra">Ver todas las gorras</a></div></section>

<section class="seccion" style="padding-top:0" aria-labelledby="t-cat"><div class="envoltura"><h2 id="t-cat" class="oculto">Categorías</h2><div class="categorias">
  <a class="cat revela" href="coleccion.html?tipo=Gorra"><img src="a/img/cat-gorras.webp" alt="Repisa de gorras en la tienda de Malinalco" width="864" height="1080" loading="lazy"><div class="cat__texto"><div><span class="cuenta-cat" data-cuenta="Gorra"></span><h3>Gorras</h3></div><span class="flecha">{I["flecha"]}</span></div></a>
  <a class="cat revela" style="--d:.08s" href="coleccion.html?tipo=Ropa"><img src="a/img/cat-ropa.webp" alt="Rack de playeras y jerseys" width="864" height="1080" loading="lazy"><div class="cat__texto"><div><span class="cuenta-cat" data-cuenta="Ropa"></span><h3>Ropa</h3></div><span class="flecha">{I["flecha"]}</span></div></a>
  <a class="cat revela" style="--d:.16s" href="coleccion.html?tipo=Perfume"><img src="a/img/cat-perfumes.webp" alt="Perfumes árabes y de diseñador en la repisa" width="864" height="1080" loading="lazy"><div class="cat__texto"><div><span class="cuenta-cat" data-cuenta="Perfume"></span><h3>Perfumes</h3></div><span class="flecha">{I["flecha"]}</span></div></a>
</div></div></section>

<section class="seccion" style="padding-top:0" aria-labelledby="t-marcas"><div class="envoltura"><div class="seccion__cab revela"><div><p class="dato">Por marca</p><h2 id="t-marcas">Las casas que traemos</h2></div></div><div class="marcas revela" data-marcas></div></div></section>

{SECCION_TALLAS}

<section class="seccion" aria-labelledby="t-decants"><div class="envoltura decants">
  <div class="decants__foto revela"><img src="a/img/cat-perfumes.webp" alt="Perfumes en la tienda" width="864" height="1080" loading="lazy"></div>
  <div class="revela" style="--d:.1s"><p class="dato">Perfumes y decants</p><h2 id="t-decants">Prueba antes de ir por la botella</h2>
    <p class="texto-sec" style="margin-top:1rem">Un decant es una porción del perfume original pasada a un atomizador de viaje. Mismo aroma, precio de prueba.</p>
    <div class="comparar"><div><span class="dato">Decant</span><b>5 ml</b><p>Desde $90. Para probarlo varios días o llevarlo contigo.</p></div><div><span class="dato">Botella</span><b>100 ml</b><p>La presentación completa, en su caja.</p></div></div>
    <a class="boton" href="coleccion.html?tipo=Perfume">Ver perfumes {I["flecha"]}</a></div>
</div></section>

{SECCION_CUIDADO}

<section class="seccion" id="visita" aria-labelledby="t-visita"><div class="envoltura visita">
  <div class="revela"><p class="dato">La tienda</p><h2 id="t-visita">Pásate por el mostrador</h2>
    <p class="texto-sec" style="margin-top:1rem">Pruébatela, aparta la tuya o recoge tu pedido sin costo.</p>
    <dl><dt>Dónde</dt><dd>Malinalco, Estado de México</dd><dt>Horario</dt><dd>[Horario por confirmar]</dd><dt>Contacto</dt><dd>Mensaje directo en <a href="{IG}" target="_blank" rel="noopener">Instagram</a></dd></dl>
    <a class="boton" href="{MAPA}" target="_blank" rel="noopener">{I["pin"]} Cómo llegar</a></div>
  <div class="mapa revela" style="--d:.1s"><iframe title="Ubicación de Yahir Shop en Google Maps" loading="lazy" referrerpolicy="no-referrer-when-downgrade" src="https://www.google.com/maps?q=18.9517020,-99.4955493&z=17&output=embed"></iframe></div>
</div></section>
''' + PIE

COLECCION = cabeza("Colección · Yahir Shop", "Gorras, ropa y perfumes originales.", "coleccion.html") + '''
<section class="seccion" style="padding-top:2.5rem"><div class="envoltura">
  <p class="dato">Colección</p><h1 class="titular" style="font-size:clamp(3rem,8vw,6rem);margin:.4rem 0 1.6rem" data-col-titulo>Todo</h1>
  <div class="barra-col"><div class="chips" role="group" aria-label="Categoría"><button class="chip" type="button" data-tipo="Todo">Todo</button><button class="chip" type="button" data-tipo="Gorra">Gorras</button><button class="chip" type="button" data-tipo="Ropa">Ropa</button><button class="chip" type="button" data-tipo="Perfume">Perfumes</button></div>
    <div style="display:flex;gap:1rem;align-items:center"><span data-col-cuenta aria-live="polite"></span><label class="oculto" for="orden">Ordenar</label><select id="orden"><option value="precio-desc">Precio: mayor a menor</option><option value="precio-asc">Precio: menor a mayor</option><option value="nombre">Nombre</option></select></div></div>
  <div class="rejilla" data-rejilla></div>
</div></section>
''' + PIE

PRODUCTO = cabeza("Producto · Yahir Shop", "Ficha de producto.") + f'''
<section class="envoltura ficha" data-ficha>
  <div class="galeria"><div class="prod__foto"><div class="prod__marcador"><img src="a/img/rostro-negativo.webp" alt="" width="200" height="200"><span>Foto en camino</span></div></div><div class="prod__foto"><div class="prod__marcador"><span>Vista lateral</span></div></div><div class="prod__foto"><div class="prod__marcador"><span>Detalle</span></div></div></div>
  <div class="compra">
    <div><p class="dato" data-p-marca></p><h1 data-p-nombre style="margin-top:.5rem"></h1></div>
    <p class="precio" data-p-precio></p>
    <div class="opciones"><fieldset><legend>Talla</legend><div class="botones-talla" data-p-tallas></div></fieldset>
      <fieldset data-grupo-color><legend>Color</legend><div class="botones-talla" data-p-colores></div></fieldset>
      <a class="enlace" href="ayuda.html#tallas" data-p-guia style="font-size:.88rem">¿Cuál es mi talla?</a></div>
    <p class="existencia" data-p-existencia></p>
    <div style="display:grid;gap:.6rem"><button class="boton" type="button">Agregar al carrito</button><a class="boton contorno" href="{IG}" target="_blank" rel="noopener">Apártala por mensaje</a></div>
    <div class="ficha-tecnica">
      <details open><summary>Ficha técnica</summary><div class="cuerpo"><dl class="specs" data-p-specs></dl><div data-p-desc></div></div></details>
      <details><summary>Envíos y recolección</summary><div class="cuerpo"><p>Envíos a todo México con guía. Preparamos tu pedido en 1 a 2 días hábiles. Recoge gratis en la tienda de Malinalco.</p></div></details>
      <details><summary>Cambios</summary><div class="cuerpo"><p>7 días naturales para cambio de talla o modelo, sin uso y con etiquetas. <a href="ayuda.html#cambios">Ver políticas</a>.</p></div></details>
    </div>
  </div>
</section>
<section class="seccion"><div class="envoltura"><div class="seccion__cab"><h2>También te puede gustar</h2></div><div class="rejilla" data-relacionados></div></div></section>
''' + PIE

def md_a_html(ruta):
    import re
    out, lista = [], None
    for l in open(ruta, encoding="utf-8").read().splitlines():
        if l.startswith("# ") or l.startswith("> "): continue
        if l.startswith("## "): out.append(f'<h3 id="{re.sub(r"[^a-z]", "", l[3:].split()[0].lower())}" style="margin:2.2rem 0 .8rem">{l[3:]}</h3>'); continue
        if l.startswith("- "):
            if lista is None: out.append("<ul class='texto-sec' style='display:grid;gap:.5rem;padding-left:1.2rem'>"); lista = True
            out.append("<li>" + re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", l[2:]) + "</li>"); continue
        if lista: out.append("</ul>"); lista = None
        if l.strip(): out.append("<p class='texto-sec' style='margin:.5rem 0'>" + re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", l) + "</p>")
    if lista: out.append("</ul>")
    return "\n".join(out)

AYUDA = cabeza("Ayuda · Yahir Shop", "Guía de tallas, cuidado de gorras y políticas de compra.") + SECCION_TALLAS + SECCION_CUIDADO + f'''
<section class="seccion" id="politicas" aria-labelledby="t-pol"><div class="envoltura" style="max-width:52rem"><p class="dato">Políticas</p><h2 id="t-pol">Políticas de compra</h2>
{md_a_html(R.parent / "contenido" / "politicas.md")}
<span id="envios"></span><span id="cambios"></span><span id="privacidad"></span></div></section>''' + PIE

for nombre, html in {"index.html": INDEX, "coleccion.html": COLECCION, "producto.html": PRODUCTO, "ayuda.html": AYUDA}.items():
    (R / nombre).write_text(html, encoding="utf-8")
print("listo")
