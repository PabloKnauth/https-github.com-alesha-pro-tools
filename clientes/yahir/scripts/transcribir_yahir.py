"""Palabras de un corte completo de Yahir (Whisper sobre todo el audio: trozos.py alucina en pedazos muy cortos)."""
import sys, json
sys.path.insert(0, "/home/user/https-github.com-alesha-pro-tools/.claude/skills/replicar-estilo/scripts")
from comun import transcribe
BASE = "Yahir Shop, gorras, tier list, gorra curva ajustable, trucker de malla, plana cerrada, outfit, regalo, talla."
EXTRA = sys.argv[3] if len(sys.argv) > 3 else ""  # nombres propios del video (p. ej. "Malinalco, WhatsApp, Navidad")
w = transcribe(sys.argv[1], prompt=(BASE + " " + EXTRA).strip())
json.dump(w, open(sys.argv[2], "w"), ensure_ascii=False)
print(len(w), "palabras:", " ".join(x[2] for x in w))
