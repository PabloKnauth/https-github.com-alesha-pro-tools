"""Catálogo de Yahir Shop para Shopify: solo productos ORIGINALES (las réplicas se excluyen).
Fuente: Productos_Yahir_Shop___ROJU_1_3.xlsx. Uso: python3 catalogo/generar.py <xlsx>
Salida: catalogo/productos.json y catalogo/shopify-productos.csv (importación de Shopify)."""
import csv, json, re, sys, unicodedata
import openpyxl

# Correcciones de nombre y marca (errores de captura). Las dudosas se marcan en "revisar".
MARCAS = {"31hats": "31 Hats", "31 hats": "31 Hats", "barbas hats": "Barbas Hats", "rude awakeings": "Rude Awakenings",
          "innedit": "Innedit", "anymore": "Anymore", "dandy hast": "Dandy Hats", "rico hats": "Rico Hats", "ed hardy": "Ed Hardy",
          "baez": "Baez", "dreamer hats": "Dreamer Hats", "new era": "New Era", "multimarca": "Yahir Shop Selección",
          "diablos": "Diablos Rojos", "essencials": "Fear of God Essentials", "alo": "Alo", "puma": "Puma", "nike": "Nike",
          "american fly": "American Fly", "bharara/mast": "Bharara", "afnaf": "Afnan", "arabiyat prestige": "Arabiyat Prestige",
          "lattafa": "Lattafa", "bharara": "Bharara", "rasasi": "Rasasi", "al haramain": "Al Haramain", "armaf": "Armaf",
          "nautica": "Nautica", "rabanne": "Rabanne", "jean paul gaultier": "Jean Paul Gaultier", "5.7": "5.7"}
NOMBRES = {"Champions White": "Champions", "La Thorns Take Notes": "LA Thorns Take Notes", "La xoxo San valentin 2.0": "LA XOXO San Valentín 2.0",
  "NY San valentin Perlas": "NY San Valentín Perlas", "San valentin 2.0": "San Valentín 2.0", "La electtric": "LA Electric",
  "Concret jungle": "Concrete Jungle", "Take notes who the F*ck is 31?": "Take Notes «Who Is 31?»", "Back pack BoyzLa mochila": "Backpack Boyz LA Mochila",
  "77 Last Edition": "77 Last Edition", "Son of Gog Black": "Son of God Black", "Hot Company Yellow": "Hot Company",
  "Odyssey Mandarin Sky": "Odyssey Mandarin Sky", "9.Opm Eau de Parfum": "9PM", "9.0am Dive Eau de parfum": "9AM Dive",
  "khamrha Eau de parfum": "Khamrah", "Marwa Eau de parfum": "Marwa", "Bharara King Eau de parfum": "King",
  "Hawas Verde Eau de parfum": "Hawas (verde)", "Hawas Elixir Eau de parfum": "Hawas Elixir", "Azlan Oud Bleu Edition": "Amber Oud Bleu Edition",
  "Club de Nuit Untold": "Club de Nuit Untold", "Yara Tous": "Yara Tous", "Voyege Eau de Toilette": "Voyage", "Phantom Parfum": "Phantom Parfum",
  "Romme Melancholia Pour Homme": "Rome Melancholia Pour Homme", "Jean Paul Gaultier Le Male Elixir Parfum": "Le Male Elixir",
  "Hawas Ice For Him": "Hawas Ice", "Fear Of God Essencials": "Essentials Tee", "Fear of god Essentials oullover Hoodie": "Essentials Pullover Hoodie",
  "Fear of god Essentials Full Zip Hoodie": "Essentials Full Zip Hoodie", "Sueter Alo Crew Neck Pullover": "Crew Neck Pullover",
  "Chamarra PUMA T7 Overside Woven Track Jacket": "T7 Oversized Woven Track Jacket", "Chamarra Coach Midnight": "Coach Jacket Midnight",
  "Jersey DIABLOS DE MEXICO": "Jersey Diablos Rojos del México", "Jersey ANYMORE BRUCE RACING": "Jersey Bruce Racing",
  "Playera Sin Mangas Creneo": "Playera sin mangas Cráneo"}
REVISAR = {"Take Notes «Who Is 31?»": "El nombre original incluye una grosería; lo publicamos sin ella (tono de marca).",
  "Son of God Black": "En la hoja dice «Son of Gog». Confirmar nombre.", "Hot Company": "Marca capturada como «5.7». Confirmar marca.",
  "Heavens Weath 6": "¿«Heaven's Wrath 6»? Confirmar nombre.", "Hawas (verde)": "Rasasi tiene varias Hawas; confirmar cuál es la botella verde.",
  "Rome Melancholia Pour Homme": "Confirmar nombre y casa (en la hoja: «Romme Melancholia», Bharara/Mast).",
  "Coach Jacket Midnight": "Marca capturada como Nike; confirmar.", "Marwa": "Sin pirámide olfativa oficial encontrada."}

def limpio(s): return re.sub(r"\s+", " ", str(s or "")).strip()
def handle(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")
def titulo_playera(n):
    n = re.sub(r"\bOverside\b", "Oversize", n, flags=re.I)
    return n.replace("  ", " ").replace("Beish", "Beige")
def color(c): return limpio(c).replace("Beish", "Beige").replace("Blanca(Manchas)", "Blanca con manchas").capitalize() if c else ""

wb = openpyxl.load_workbook(sys.argv[1], data_only=True)
productos = {}
for hoja, tipo in (("Gorras", "Gorra"), ("Ropa", "Ropa"), ("Perfumes", "Perfume")):
    for r in wb[hoja].iter_rows(min_row=3, values_only=True):
        cat, nombre, marca, calidad, talla, col, precio, exist, _, nota = r[1:11]
        if not nombre or not precio or "replica" in limpio(calidad).lower(): continue
        nombre = NOMBRES.get(limpio(nombre), limpio(nombre))
        if tipo == "Ropa": nombre = titulo_playera(nombre)
        marca = MARCAS.get(limpio(marca).lower(), limpio(marca))
        nota = limpio(nota)
        if tipo == "Gorra":
            sub = "59FIFTY" if "59fifty" in nombre.lower() else ("9FIFTY" if "9fifty" in nombre.lower() else "Ajustable")
            v_talla = limpio(talla).replace("71/8", "7 1/8").replace("71/4", "7 1/4").replace("73/8", "7 3/8").replace("71/2", "7 1/2").replace("7(", "7 (")
            if v_talla.lower() in ("ajustable", "única", "unica"): v_talla = "Ajustable"
            nombre_v = re.sub(r"\s*59f+fty\b", "", nombre, flags=re.I).strip()
            t = f"{marca} {nombre_v}".strip() if marca != "New Era" else f"New Era {nombre_v}{' 59FIFTY' if sub=='59FIFTY' else ''}"
            if marca == "New Era" and sub == "9FIFTY": t = f"New Era {re.sub(r' 9Fifty','',nombre_v)} 9FIFTY"
        elif tipo == "Ropa":
            t, v_talla = (f"{marca} {nombre}" if marca not in ("Yahir Shop Selección",) and marca.split()[0].lower() not in nombre.lower() else nombre), limpio(talla).upper()
        else:
            pres = limpio(talla).upper().replace("1OOML", "100ML").replace(" ", "")
            v_talla = "Decant 5 ml" if "DECANT" in pres else pres.replace("ML", " ml")
            t = f"{marca} {nombre}" if "decant" not in limpio(cat).lower() else f"Decant {marca} {nombre}"
        if "Seminueva" in nota: t += " (seminueva)"
        clave = handle(t)
        p = productos.setdefault(clave, {"handle": clave, "titulo": t, "tipo": tipo, "marca": marca, "variantes": [], "notas": set(),
                                        "revisar": REVISAR.get(nombre, ""), "seminueva": "Seminueva" in nota})
        if tipo == "Ropa" and "talla menos" in nota.lower(): p["notas"].add("Corte amplio: pide una talla menos a la tuya.")
        col = color(col)
        ex = next((v for v in p["variantes"] if v["talla"] == v_talla and v["color"] == col), None)
        if ex: ex["existencias"] += int(exist or 0)
        else: p["variantes"].append({"talla": v_talla, "color": col, "precio": float(precio), "existencias": int(exist or 0)})
TITULOS = {  # títulos finales limpios
 "Ed Hardy LA VIRGEN": "Ed Hardy La Virgen", "Innedit A loving ape": "Innedit A Loving Ape", "Innedit Glow in The Dark": "Innedit Glow in the Dark",
 "Playera Fear Of God Essencials": "Fear of God Essentials Tee", "Fear of God Essentials Essentials Full Zip Hoodie": "Fear of God Essentials Full Zip Hoodie",
 "Fear of God Essentials Essentials Pullover Hoodie": "Fear of God Essentials Pullover Hoodie", "Afnan Odyssey Mandarin Sky": "Armaf Odyssey Mandarin Sky",
 "Decant Afnan Odyssey Mandarin Sky": "Decant Armaf Odyssey Mandarin Sky", "Chaleco American Fly 2652": "American Fly Chaleco 2652",
 "Jersey Diablos Rojos del México": "Diablos Rojos del México Jersey", "Playera oversize New York Grecas": "Playera Oversize New York Grecas",
 "New Era Alebrijes Pastels Collection (seminueva)": "New Era Alebrijes Pastels Collection 59FIFTY (seminueva)",
 "New Era Los Angeles Dodgers Año Nuevo Chino 2025": "New Era Los Angeles Dodgers Año Nuevo Chino 2025 59FIFTY",
 "New Era Los Angeles Dodgers MLB Shohei Ohtani": "New Era Los Angeles Dodgers Shohei Ohtani 59FIFTY",
 "New Era Tigres de Quintana Roo": "New Era Tigres de Quintana Roo 59FIFTY",
 "New Era Hat Club Exclusive Jae Tips \"Forever\"San Francisco Gigans 1984 59fifty 59FIFTY (seminueva)": "New Era Hat Club Exclusive Jae Tips «Forever» San Francisco Giants 1984 59FIFTY (seminueva)",
 "New Era Reading Fightin Phils\"Cream Chipped Beef\"Theme Nights 59fifty 59FIFTY (seminueva)": "New Era Reading Fightin Phils «Cream Chipped Beef» Theme Nights 59FIFTY (seminueva)",
 "New Era San Diego Padres (Edicion Especial de La Serie de CDMX 2023 59fifty 59FIFTY (seminueva)": "New Era San Diego Padres Serie de la Ciudad de México 2023 59FIFTY (seminueva)",
 "New Era San Francisco49ers Active Two-Tone59Fifty Fitted 59Fifty 59FIFTY": "New Era San Francisco 49ers Active Two-Tone 59FIFTY",
 "New Era NY Team League \"EAST\" 59Fifty 59FIFTY": "New Era NY Team League «East» 59FIFTY",
 "New Era Yankees Edicion Smarties 59fifty 59FIFTY (seminueva)": "New Era New York Yankees Edición Smarties 59FIFTY (seminueva)",
 "New Era Yankees MLB x Big League Chew (Watermelon Flavor Pack) 9FIFTY": "New Era New York Yankees x Big League Chew Watermelon 9FIFTY",
}
for p in list(productos.values()):
    t = TITULOS.get(p["titulo"], p["titulo"])
    t = re.sub(r"\s*59fifty(\s+59FIFTY)?", " 59FIFTY", t, flags=re.I).replace("Fitted 59FIFTY", "59FIFTY")
    t = re.sub(r"\b(BOSTON|DINOSAURIO|DUNAMIS|GARE|IMPRESS|Tokio Japon)\b", lambda m: {"Tokio Japon": "Tokio Japón"}.get(m.group(0), m.group(0).capitalize()), t)
    p["titulo"] = t; p["handle"] = handle(t)
    if "Odyssey" in t or "Armaf" in t: p["marca"] = "Armaf"
    for v in p["variantes"]: v["color"] = v["color"].replace("Bronche", "Bronce").replace("(pastel)", " pastel")
for p in productos.values(): p["notas"] = sorted(p["notas"])
lista = sorted(productos.values(), key=lambda p: (p["tipo"], p["marca"], p["titulo"]))
json.dump(lista, open("catalogo/productos.json", "w"), ensure_ascii=False, indent=1)
print(len(lista), "productos;", sum(len(p["variantes"]) for p in lista), "variantes;", sum(v["existencias"] for p in lista for v in p["variantes"]), "piezas")
for t in ("Gorra", "Ropa", "Perfume"): print(t, sum(1 for p in lista if p["tipo"] == t))
