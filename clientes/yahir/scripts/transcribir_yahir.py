"""Palabras de un corte completo de Yahir (Whisper sobre todo el audio: trozos.py alucina en pedazos muy cortos)."""
import sys, json
sys.path.insert(0, "/home/user/https-github.com-alesha-pro-tools/.claude/skills/replicar-estilo/scripts")
from comun import transcribe
w = transcribe(sys.argv[1], prompt="Yahir Shop, gorras, tier list, gorra curva ajustable, trucker de malla, plana cerrada, outfit, regalo, talla.")
json.dump(w, open(sys.argv[2], "w"), ensure_ascii=False)
print(len(w), "palabras:", " ".join(x[2] for x in w))
