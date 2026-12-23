"""Plantilla RÁPIDA de la serie viral de Pablo Knauth (fórmula "producto absurdo"): un video por producto en minutos.

  python3 -I pk_rapido.py producto.json --lib <biblioteca> --out <dir> [--solo-montaje]

No renderiza 3D por producto: reutiliza la biblioteca de tomas animadas (personajes + cocina, ver _lib/LEEME.md) y pega encima,
anclada a la isla de la cocina, la FOTO REAL del producto recortada (pk_recorte.py). Por producto solo cambian guion, fotos y datos.
Pasos: voz Kokoro por frases completas (paco_voz.py) → montaje automático por palabras → pk_viral_props.py (props + mezcla,
efectos solo de sfx/myinstants) → Remotion PKViral (bt709) → audio a ≈ −14 LUFS → <out>/<id>.mp4

producto.json:
{"id": "freidora_oster", "dir": "pk/r_freidora",
 "frases": ["Si tu novio llega tarde …", "Y no agarrar una freidora … hasta que confiese.", "Ya que si no, te quedas sin novio.",
            "El link está en mi perfil."],            # 4 frases: gancho, producto+absurdo, remate, CTA (escritas como se pronuncian)
 "display": [["cuatro litros", "4 litros"], …],         # forma hablada → texto en pantalla
 "nombre_hud": "FREIDORA DE AIRE", "sub_nombre": "Oster digital",   # etiqueta al nombrar el producto (opcional)
 "producto": {"palabra": "freidora", "fotos": ["a_cut.png", …], "ancho_m": 0.3},   # fotos YA recortadas (PNG con alfa)
 "specs": [{"en": "4 litros", "text": "4 L", "sub": "capacidad"}, …],             # "en" = palabra (en pantalla) donde aparece
 "gag": "meterle",                                      # palabra donde empieza el uso absurdo
 "burbujas": [{"desde": 6, "hasta": 13, "text": "¡Había un tráfico horrible, amor!", "quien": "el"}],   # opcional (índices)
 "cta": {"titulo": "Freidora de aire Oster 4 L", "sub": "10 programas · ventana con luz"}}
Las palabras se buscan en orden (la primera coincidencia después de la anterior); --solo-montaje imprime el montaje sin render.
"""
import argparse, json, os, re, shutil, subprocess, sys, unicodedata

SFX = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(SFX)
ap = argparse.ArgumentParser()
ap.add_argument("producto"); ap.add_argument("--lib", required=True); ap.add_argument("--out", required=True)
ap.add_argument("--solo-montaje", action="store_true")
ap.add_argument("--chrome", default="/opt/pw-browsers/chromium_headless_shell-1243/chrome-headless-shell-linux64/chrome-headless-shell")
a = ap.parse_args()
P = json.load(open(a.producto, encoding="utf-8")); base = os.path.dirname(os.path.abspath(a.producto))
OUT = os.path.abspath(a.out); os.makedirs(OUT, exist_ok=True)

def run(*c, **k): subprocess.run([str(x) for x in c], check=True, **k)

# ---------- 1. voz ----------
voz = os.path.join(OUT, "voz")
if not os.path.exists(voz + ".json"):
    open(os.path.join(OUT, "guion.txt"), "w", encoding="utf-8").write("\n".join(P["frases"]) + "\n")
    json.dump(P.get("display", []), open(os.path.join(OUT, "display.json"), "w"), ensure_ascii=False)
    run(sys.executable, "-I", os.path.join(SFX, "paco_voz.py"), os.path.join(OUT, "guion.txt"), voz, "--voz", P.get("voz", "kokoro:ef_dora"),
        "--speed", P.get("speed", 1.1), "--pausa", P.get("pausa", 0.25), "--display", os.path.join(OUT, "display.json"))
V = json.load(open(voz + ".json", encoding="utf-8")); W = V["words"]

def norm(s): return re.sub(r"[^a-z0-9.]", "", unicodedata.normalize("NFD", s.lower()).encode("ascii", "ignore").decode())
def buscar(txt, desde=0):
    t = norm(txt)
    for i in range(desde, len(W)):
        if norm("".join(x["w"] for x in W[i:i + 4])).startswith(t): return i
    raise SystemExit(f"No encuentro la palabra «{txt}» en la voz (desde {desde}): {[x['w'] for x in W[desde:desde + 30]]}")
ini_frase = [next(i for i, w in enumerate(W) if w["sent"] == k) for k in range(4)]

# ---------- 2. montaje automático ----------
LIB = os.path.abspath(a.lib)
def lib_ancla(n):
    f = os.path.join(LIB, n + ".ancla.json"); return json.load(open(f)) if os.path.exists(f) else None
fotos = [f if os.path.isabs(f) else os.path.join(base, f) for f in P["producto"]["fotos"]]
pub = os.path.join(R, "public", P["dir"]); os.makedirs(pub, exist_ok=True)
for k, f in enumerate(fotos): shutil.copy(f, os.path.join(pub, f"prod_{k}.png"))
ancho = P["producto"].get("ancho_m", 0.3)
def prod(lib, k=0, **o): return {"img": f"{P['dir']}/prod_{k % len(fotos)}.png", "w": ancho, "ancla": lib_ancla(lib), **o}

shots = []  # [lib, inicio(palabra), opciones]
def toma(lib, ini, **o): shots.append([lib, ini, {"z0": 1.0, "z1": 1.04, "loop": True, **o}])
# gancho: plano general y luego él / ella alternando cada ~2.2 s
toma("lib_ancha", 0)
t_ult, quien = W[0]["s"], 0
b0 = [b for b in P.get("burbujas", []) if b["desde"] < ini_frase[1]]
for b in b0: toma("lib_el" if b.get("quien") == "el" else "lib_ella", b["desde"])  # cada globo, en la toma de quien habla
for i in (range(1, ini_frase[1]) if not b0 else []):
    if W[i]["s"] - t_ult >= (1.3 if len(shots) == 1 else 2.2) and W[ini_frase[1]]["s"] - W[i]["s"] > 0.8:
        toma(["lib_el", "lib_ella"][quien], i); quien ^= 1; t_ult = W[i]["s"]
# frase 2: ella mira → producto (entra) → especificaciones → gag
toma("lib_mira", ini_frase[1])
ip = buscar(P["producto"]["palabra"], ini_frase[1])
toma("lib_isla", ip, prod=prod("lib_isla", 0, mov="entra"), sub_y=0.84)
ig = buscar(P["gag"], ip)
huds, movs, fondos = [], ["giro", "flota", "zoom"], ["lib_isla", "lib_isla2"]
nombre_fin = buscar(P["specs"][0]["en"], ip) if P["specs"] else ig
huds.append([ip, nombre_fin, P.get("nombre_hud", " ".join(P["cta"]["titulo"].split()[:3])).upper(), P.get("sub_nombre", ""), 0.5, 0.2])
pos, t_corte = ip, W[ip]["s"]
for k, sp in enumerate(P["specs"]):
    i = buscar(sp["en"], pos); pos = i + 1
    fin = buscar(P["specs"][k + 1]["en"], pos) if k + 1 < len(P["specs"]) else ig
    huds.append([i, fin, sp["text"], sp.get("sub", ""), 0.5, 0.2 if k % 2 == 0 else 0.24])
    if W[i]["s"] - t_corte >= 1.2:  # no cortar más seguido que 1.2 s
        lib = fondos[sum(1 for x in shots if x[0].startswith("lib_isla")) % 2]; toma(lib, i, prod=prod(lib, k + 1, mov=movs[k % 3]), sub_y=0.84); t_corte = W[i]["s"]
toma("lib_gag", ig, prod=prod("lib_gag", 0), sacude=0.15)
# remate: él confiesa → ella triste ; CTA
ic = max(ig + 1, ini_frase[2] - 2)
toma("lib_confiesa", ic, prod=prod("lib_confiesa", 0), sacude=0.25)
it = ini_frase[2] + max(1, (ini_frase[3] - ini_frase[2]) // 2)
toma("lib_triste", it)
shots.sort(key=lambda s: s[1])
burb = [[b["desde"], b["hasta"], b["text"], 0.55 if b.get("quien") == "el" else 0.45, 0.15, "der" if b.get("quien") == "el" else "izq"]
        for b in P.get("burbujas", [])]
M = {"dir": P["dir"], "final": 1.2, "fps_seq": 12, "shots": shots, "huds": huds, "bubbles": burb, "taps": [],
     "cta": {"word": ini_frase[3], "img": "cta_prod", "titulo": P["cta"]["titulo"], "sub": P["cta"]["sub"], "boton": "LINK EN MI PERFIL", "contain": True},
     "sfx": [["cortes", "whoosh_3", -8], ["huds", "pop_1", -6], [ig, "subida_1", -10], [ic, "boom_1", -9],
             [it, "triste_1", -12], [ini_frase[3] + 1, "ding_1", -6]]}
json.dump(M, open(os.path.join(OUT, "montaje.json"), "w"), ensure_ascii=False, indent=1)
for lib, ini, o in shots: print(f"{W[ini]['s']:6.2f}s  {lib:13s} «{W[ini]['w']}»" + (f"  prod {o['prod'].get('mov', '')}" if "prod" in o else ""))
if a.solo_montaje: sys.exit(0)

# ---------- 3. poses (enlaces a la biblioteca) + props + mezcla ----------
poses = os.path.join(OUT, "poses"); shutil.rmtree(poses, ignore_errors=True); os.makedirs(poses)
for j, (lib, _i, _o) in enumerate(shots): os.symlink(os.path.join(LIB, lib), os.path.join(poses, f"{j:02d}_{lib}"))
shutil.copy(fotos[0], os.path.join(poses, "cta_prod.png"))
run(sys.executable, "-I", os.path.join(SFX, "pk_viral_props.py"), os.path.join(OUT, "montaje.json"), voz + ".json", voz + ".wav", poses, OUT)

# ---------- 4. render + audio ----------
mudo = os.path.join(OUT, "video_mudo.mp4")
run("npx", "remotion", "render", "src/index.ts", "PKViral", mudo, f"--props={os.path.join(OUT, 'props.json')}", "--color-space=bt709",
    "--concurrency=3", f"--browser-executable={a.chrome}", cwd=R, stdout=subprocess.DEVNULL)
mez = os.path.join(OUT, "mezcla.wav")
med = subprocess.run(["ffmpeg", "-hide_banner", "-i", mez, "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr
lufs = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", med)[-1]); g = round(-14 - lufs + 0.7, 2)  # +0.7: el limitador baja ≈0.7
final = os.path.join(OUT, P["id"] + ".mp4")
run("ffmpeg", "-nostdin", "-v", "error", "-y", "-i", mudo, "-i", mez, "-map", "0:v", "-map", "1:a", "-c:v", "copy",
    "-af", f"volume={g}dB,alimiter=limit=0.8:level=false", "-c:a", "aac", "-b:a", "192k", "-shortest", final)
print("LISTO", final)
