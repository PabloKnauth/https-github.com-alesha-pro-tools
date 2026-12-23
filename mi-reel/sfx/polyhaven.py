"""Baja recursos CC0 de Poly Haven (modelos glTF, texturas, HDRI) a ~/.cache/polyhaven/<tipo>/<id>/.
Uso: python3 -I polyhaven.py model pot_enamel_01 [1k]   |  texture marble_01  |  hdri brown_photostudio_02
Imprime la carpeta. Ya bajado = no vuelve a bajar. Hosts: api.polyhaven.com, dl.polyhaven.org."""
import json, os, sys, urllib.request

def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "mi-reel"}), timeout=60) as r:
        return r.read()

def bajar(tipo, aid, res="1k"):
    out = os.path.expanduser(f"~/.cache/polyhaven/{tipo}/{aid}")
    os.makedirs(out, exist_ok=True)
    files = json.loads(get(f"https://api.polyhaven.com/files/{aid}"))
    if tipo == "hdri":
        f = files["hdri"][res]["hdr"]; lista = [(os.path.basename(f["url"]), f["url"])]
    elif tipo == "model":
        g = files["gltf"][res]["gltf"]; lista = [(os.path.basename(g["url"]), g["url"])]
        lista += [(rel, v["url"]) for rel, v in g.get("include", {}).items()]
    else:  # texture: mapas sueltos en jpg (difuso, normal GL, rugosidad, AO/ARM)
        lista = []
        for mapa in ("Diffuse", "nor_gl", "Rough", "arm", "Displacement"):
            if mapa in files and res in files[mapa]:
                f = files[mapa][res].get("jpg") or files[mapa][res].get("png")
                lista.append((f"{mapa}{os.path.splitext(f['url'])[1]}", f["url"]))
    for rel, url in lista:
        dst = os.path.join(out, rel)
        if os.path.abspath(dst).startswith(out) and not os.path.exists(dst):
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            open(dst, "wb").write(get(url))
    return out

if __name__ == "__main__":
    print(bajar(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else "1k"))
