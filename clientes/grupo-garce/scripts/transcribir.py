import sys, json, os
sys.path.insert(0, "/home/user/https-github.com-alesha-pro-tools/.claude/skills/replicar-estilo/scripts")
from comun import transcribe
src, out = sys.argv[1], sys.argv[2]
w = transcribe(src, prompt="Departamentos, amenidades, inversión, crédito, Infonavit, preventa.")
json.dump(w, open(out, "w"), ensure_ascii=False)
print(os.path.basename(src), len(w), "palabras")
print(" ".join(x[2] for x in w))
