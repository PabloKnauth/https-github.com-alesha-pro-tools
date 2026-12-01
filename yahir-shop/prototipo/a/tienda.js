(function () {
  "use strict";
  document.documentElement.classList.add("js");
  var C = window.CATALOGO || [], $ = function (s, r) { return (r || document).querySelector(s); }, $$ = function (s, r) { return [].slice.call((r || document).querySelectorAll(s)); };
  var CORONA = '<svg class="prod__corona" viewBox="0 0 120 80" aria-hidden="true"><path d="M8 72 14 14l26 30L60 6l20 38 26-30 6 58z"/></svg>';
  var dinero = function (n) { return "$" + n.toLocaleString("es-MX") + " MXN"; };
  var esc = function (s) { return String(s).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); };
  var precio = function (p) { var m = Math.min.apply(null, p.variantes.map(function (v) { return v.precio; })); return m; };
  var piezas = function (p) { return p.variantes.reduce(function (s, v) { return s + v.existencias; }, 0); };
  var nombreSinMarca = function (p) { return p.titulo.replace(p.marca + " ", "").replace("Decant " + p.marca + " ", ""); };
  var TIPOS = { Gorra: "gorras", Ropa: "ropa", Perfume: "perfumes" };

  function tarjeta(p) {
    var tallas = p.variantes.map(function (v) { return v.talla.replace(/\s*\(.*\)/, ""); }).filter(function (t, i, a) { return a.indexOf(t) === i; }).join(" · ");
    var et = [];
    if (p.seminueva) et.push('<span class="semi">Seminueva</span>');
    if (p.decant) et.push("<span>Decant 5 ml</span>");
    return '<a class="prod" href="producto.html?p=' + encodeURIComponent(p.handle) + '">' +
      '<div class="prod__foto"><div class="prod__marcador"><img src="a/img/rostro-negativo.webp" alt="" width="200" height="200" loading="lazy"><span>Foto en camino</span></div>' +
      (et.length ? '<div class="etiqueta">' + et.join("") + "</div>" : "") + CORONA + "</div>" +
      '<div><p class="prod__marca">' + esc(p.marca) + '</p><p class="prod__nombre">' + esc(nombreSinMarca(p)) + "</p></div>" +
      '<div class="prod__pie"><span class="prod__precio">' + dinero(precio(p)) + '</span><span class="prod__talla">' + esc(tallas) + "</span></div></a>";
  }

  // Portada: letras de CORÓNATE.
  var h1 = $(".portada h1[data-partir]");
  if (h1) {
    var i = 0;
    $$(".linea", h1).forEach(function (l) {
      l.innerHTML = l.textContent.split("").map(function (c) { return '<span class="letra" style="--i:' + i++ + '">' + (c === " " ? "&nbsp;" : esc(c)) + "</span>"; }).join("");
    });
  }
  var vid = $(".portada video");
  if (vid && matchMedia("(prefers-reduced-motion: reduce)").matches) { vid.removeAttribute("autoplay"); vid.pause(); }

  // La repisa
  var pista = $("[data-repisa]");
  if (pista) {
    var sel = C.filter(function (p) { return p.tipo === pista.dataset.repisa; }).sort(function (a, b) { return precio(b) - precio(a); }).slice(0, +pista.dataset.max || 12);
    pista.innerHTML = sel.map(tarjeta).join("");
    var x0, s0, mov = false;
    pista.addEventListener("pointerdown", function (e) { if (e.pointerType !== "mouse") return; x0 = e.clientX; s0 = pista.scrollLeft; mov = false; pista.classList.add("arrastrando"); pista.setPointerCapture(e.pointerId); });
    pista.addEventListener("pointermove", function (e) { if (x0 == null) return; var d = e.clientX - x0; if (Math.abs(d) > 4) mov = true; pista.scrollLeft = s0 - d; });
    var fin = function () { x0 = null; pista.classList.remove("arrastrando"); };
    pista.addEventListener("pointerup", fin); pista.addEventListener("pointercancel", fin);
    pista.addEventListener("click", function (e) { if (mov) { e.preventDefault(); mov = false; } }, true);
    $$("[data-mover]").forEach(function (b) { b.addEventListener("click", function () { pista.scrollBy({ left: +b.dataset.mover * pista.clientWidth * 0.8, behavior: "smooth" }); }); });
  }

  // Conteos por categoría y marcas
  $$("[data-cuenta]").forEach(function (el) { var n = C.filter(function (p) { return p.tipo === el.dataset.cuenta; }).length; el.textContent = n + " modelos"; });
  var mb = $("[data-marcas]");
  if (mb) {
    var cuenta = {};
    C.filter(function (p) { return p.tipo === "Gorra"; }).forEach(function (p) { cuenta[p.marca] = (cuenta[p.marca] || 0) + 1; });
    mb.innerHTML = Object.keys(cuenta).sort(function (a, b) { return cuenta[b] - cuenta[a]; }).map(function (m) { return '<a href="coleccion.html?tipo=Gorra&marca=' + encodeURIComponent(m) + '">' + esc(m) + "<b>" + cuenta[m] + "</b></a>"; }).join("");
  }

  // Medidor de talla 59FIFTY (tabla oficial de New Era; entre dos tallas, la mayor)
  var TALLAS = [["6 7/8", 54.9], ["7", 55.8], ["7 1/8", 56.8], ["7 1/4", 57.7], ["7 3/8", 58.7], ["7 1/2", 59.6], ["7 5/8", 60.6], ["7 3/4", 61.5], ["7 7/8", 62.5], ["8", 63.5]];
  var med = $("#cm");
  if (med) {
    var res = $("#medidor-res"), filas = $$("[data-talla]");
    var calcular = function () {
      var cm = parseFloat(String(med.value).replace(",", "."));
      filas.forEach(function (f) { f.classList.remove("tu-talla"); });
      if (!(cm >= 50 && cm <= 66)) { res.innerHTML = "<small>Escribe el contorno de tu cabeza en centímetros (por ejemplo 57.5).</small>"; return; }
      var t = TALLAS.filter(function (x) { return x[1] >= cm - 0.05; })[0];
      if (!t) { res.innerHTML = "<small>Tu medida es mayor a 7 3/4. Escríbenos y te ayudamos a encontrarla.</small>"; return; }
      res.innerHTML = "<small>Tu talla 59FIFTY</small><b>" + t[0] + "</b><small>" + t[1].toFixed(1) + " cm · en ajustables te queda cualquiera</small>";
      var f = $('[data-talla="' + t[0] + '"]'); if (f) f.classList.add("tu-talla");
    };
    med.addEventListener("input", calcular); calcular();
  }

  // Colección
  var rej = $("[data-rejilla]");
  if (rej) {
    var q = new URLSearchParams(location.search), estado = { tipo: q.get("tipo") || "Todo", marca: q.get("marca") || "", talla: "", orden: "precio-desc" };
    var titulo = $("[data-col-titulo]"), cuentaCol = $("[data-col-cuenta]");
    var pintar = function () {
      var lista = C.filter(function (p) {
        return (estado.tipo === "Todo" || p.tipo === estado.tipo) && (!estado.marca || p.marca === estado.marca) &&
          (!estado.talla || p.variantes.some(function (v) { return v.talla.indexOf(estado.talla) === 0; }));
      });
      lista.sort(function (a, b) { return estado.orden === "precio-asc" ? precio(a) - precio(b) : estado.orden === "nombre" ? a.titulo.localeCompare(b.titulo) : precio(b) - precio(a); });
      rej.innerHTML = lista.map(tarjeta).join("") || '<p class="texto-sec">No hay productos con esos filtros.</p>';
      titulo.textContent = estado.marca || { Todo: "Todo", Gorra: "Gorras", Ropa: "Ropa", Perfume: "Perfumes y decants" }[estado.tipo];
      cuentaCol.textContent = lista.length + (lista.length === 1 ? " producto" : " productos");
      $$("[data-tipo]").forEach(function (b) { b.setAttribute("aria-pressed", b.dataset.tipo === estado.tipo && !estado.marca); });
    };
    $$("[data-tipo]").forEach(function (b) { b.addEventListener("click", function () { estado.tipo = b.dataset.tipo; estado.marca = ""; pintar(); }); });
    $("#orden").addEventListener("change", function (e) { estado.orden = e.target.value; pintar(); });
    var ft = $("#filtro-talla");
    if (ft) ft.addEventListener("change", function (e) { estado.talla = e.target.value; pintar(); });
    pintar();
  }

  // Producto
  var ficha = $("[data-ficha]");
  if (ficha) {
    var p = C.filter(function (x) { return x.handle === new URLSearchParams(location.search).get("p"); })[0] || C[0];
    document.title = p.titulo + " · Yahir Shop";
    $("[data-p-marca]").textContent = p.marca;
    $("[data-p-nombre]").textContent = nombreSinMarca(p);
    var vSel = p.variantes.filter(function (v) { return v.existencias > 0; })[0] || p.variantes[0];
    var bt = $("[data-p-tallas]"), bc = $("[data-p-colores]");
    var dibujar = function () {
      $("[data-p-precio]").textContent = dinero(vSel.precio);
      $("[data-p-existencia]").textContent = vSel.existencias === 1 ? "Última pieza disponible" : vSel.existencias + " piezas disponibles";
      var tallas = p.variantes.map(function (v) { return v.talla; }).filter(function (t, i, a) { return a.indexOf(t) === i; });
      var colores = p.variantes.map(function (v) { return v.color; }).filter(function (t, i, a) { return a.indexOf(t) === i; });
      bt.innerHTML = tallas.map(function (t) { return '<button type="button" aria-pressed="' + (t === vSel.talla) + '" data-t="' + esc(t) + '">' + esc(t.replace(/\s*\((.*)\)/, " · $1")) + "</button>"; }).join("");
      bc.innerHTML = colores.map(function (c) { return '<button type="button" aria-pressed="' + (c === vSel.color) + '" data-c="' + esc(c) + '">' + esc(c) + "</button>"; }).join("");
      $("[data-grupo-color]").hidden = colores.length < 2 && !colores[0];
    };
    ficha.addEventListener("click", function (e) {
      var b = e.target.closest("[data-t],[data-c]"); if (!b) return;
      var t = b.dataset.t || vSel.talla, c = b.dataset.c || vSel.color;
      vSel = p.variantes.filter(function (v) { return v.talla === t && v.color === c; })[0] || p.variantes.filter(function (v) { return b.dataset.t ? v.talla === t : v.color === c; })[0];
      dibujar();
    });
    dibujar();
    // Ficha técnica: solo datos verificados
    var specs = [["Marca", p.marca], ["Calidad", "Original"], ["Condición", p.seminueva ? "Seminueva" : "Nueva"]];
    var desc = "";
    if (p.tipo === "Gorra") {
      if (/59FIFTY/.test(p.titulo)) { specs.push(["Modelo", "59FIFTY"], ["Corona", "Alta, estructurada"], ["Visera", "Plana"], ["Cierre", "Cerrada (fitted), sin ajuste"]); desc = "La 59FIFTY es la gorra cerrada clásica de New Era. Como no se ajusta, revisa tu talla antes de comprar."; }
      else if (/9FIFTY/.test(p.titulo)) { specs.push(["Modelo", "9FIFTY"], ["Visera", "Plana"], ["Cierre", "Snapback ajustable"]); }
      else { specs.push(["Cierre", "Ajustable"]); desc = "Materiales y detalles del bordado: los publicamos con las fotos de la pieza."; }
    } else if (p.tipo === "Ropa") { specs.push(["Corte", /Oversize/.test(p.titulo) ? "Oversize" : "Regular"]); desc = (p.notas || []).join(" ") || "Medidas exactas de la prenda: pídelas por WhatsApp."; }
    else {
      specs.push(["Concentración", p.concentracion], ["Presentación", vSel.talla]);
      var n = p.notasOlfativas || {};
      desc = n.salida ? "<dl class='specs'><dt>Salida</dt><dd>" + esc(n.salida) + "</dd><dt>Corazón</dt><dd>" + esc(n.corazon || "") + "</dd><dt>Fondo</dt><dd>" + esc(n.fondo || "") + "</dd></dl>"
        : n.clave ? "<dl class='specs'><dt>Notas clave</dt><dd>" + esc(n.clave) + "</dd></dl>" : "Notas olfativas: las agregamos pronto.";
      if (p.decant) desc += "<p>Decant: 5 ml del perfume original, pasados de la botella de la marca a un atomizador de viaje.</p>";
    }
    $("[data-p-specs]").innerHTML = specs.map(function (s) { return "<dt>" + esc(s[0]) + "</dt><dd>" + esc(s[1]) + "</dd>"; }).join("");
    $("[data-p-desc]").innerHTML = desc.charAt(0) === "<" ? desc : "<p>" + esc(desc) + "</p>";
    $("[data-p-guia]").hidden = p.tipo === "Perfume";
    var rel = $("[data-relacionados]");
    if (rel) rel.innerHTML = C.filter(function (x) { return x.tipo === p.tipo && x.handle !== p.handle && (x.marca === p.marca || x.tipo !== "Gorra"); }).slice(0, 4).map(tarjeta).join("");
  }

  // Revelado al entrar en pantalla
  if ("IntersectionObserver" in window) {
    var io = new IntersectionObserver(function (es) { es.forEach(function (e) { if (e.isIntersecting) { e.target.classList.add("visto"); io.unobserve(e.target); } }); }, { rootMargin: "0px 0px -8% 0px" });
    $$(".revela").forEach(function (el) { io.observe(el); });
  } else $$(".revela").forEach(function (el) { el.classList.add("visto"); });
})();
