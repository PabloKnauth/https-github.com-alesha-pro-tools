"""Une catalogo/productos.json + contenido/perfumes-notas.json en prototipo/a/catalogo.js."""
import json
P = json.load(open("catalogo/productos.json")); N = json.load(open("contenido/perfumes-notas.json"))
CONC = {"Nautica Voyage": "Eau de Toilette", "Rabanne Phantom Parfum": "Parfum", "Jean Paul Gaultier Le Male Elixir": "Parfum"}
for p in P:
    if p["tipo"] == "Perfume":
        base = p["titulo"].replace("Decant ", "")
        p["notasOlfativas"] = {k: v for k, v in N.get(base, {}).items()}
        p["concentracion"] = CONC.get(base, "Eau de Parfum")
        p["decant"] = p["titulo"].startswith("Decant")
open("prototipo/a/catalogo.js", "w").write("window.CATALOGO=" + json.dumps(P, ensure_ascii=False) + ";\n")
print(len(P), "productos")
