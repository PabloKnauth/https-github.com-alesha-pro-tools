"""Arma la biblioteca de tomas de la plantilla rápida (pk_rapido.py --lib) en una carpeta: <lib>/<toma>/0000.png… y <toma>.ancla.json
  python3 -I pk_lib.py <lib> <anim_lib> [<anim_freidora>]
<anim_lib>: salida de pk_toy3d.py --anim con clientes/pablo-knauth/viral/_lib (lib_ancha, lib_isla, lib_isla2, lib_gag, lib_confiesa).
<anim_freidora>: salida --anim de la freidora (aporta lib_el, lib_ella, lib_mira, lib_triste: personajes hablando, sin producto)."""
import os, shutil, sys
lib, anim = sys.argv[1], sys.argv[2]; fr = sys.argv[3] if len(sys.argv) > 3 else ""
os.makedirs(lib, exist_ok=True)
def poner(src, nombre):
    shutil.rmtree(os.path.join(lib, nombre), ignore_errors=True); shutil.copytree(src, os.path.join(lib, nombre))
    if os.path.exists(src + ".ancla.json"): shutil.copy(src + ".ancla.json", os.path.join(lib, nombre + ".ancla.json"))
    print(nombre, len(os.listdir(os.path.join(lib, nombre))))
for d in sorted(os.listdir(anim)):
    if os.path.isdir(os.path.join(anim, d)): poner(os.path.join(anim, d), d.split("_", 1)[1])
if fr:
    for d, n in [("01_s02_el", "lib_el"), ("02_s03_ella", "lib_ella"), ("03_s04_ella_mira", "lib_mira"), ("14_s15_triste", "lib_triste")]:
        poner(os.path.join(fr, d), n)
