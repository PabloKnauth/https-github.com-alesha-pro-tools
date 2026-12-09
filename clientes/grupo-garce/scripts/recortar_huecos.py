"""Recorta en el spec las pausas > max que mide trozos.py en el corte (huecos sin voz), dejando `deja` s.
Uso: python3 recortar_huecos.py spec.json corte.cortes.json trozos.json [max=0.45] [deja=0.24]
Mapea cada hueco (tiempo del corte) a la fuente y parte el tramo (o recorta los bordes si cae en una unión).
Imprime cuántos cambió (0 = nada que hacer)."""
import json, sys
sp_p, c_p, t_p = sys.argv[1:4]
MX = float(sys.argv[4]) if len(sys.argv) > 4 else 0.45; DJ = float(sys.argv[5]) if len(sys.argv) > 5 else 0.24
sp = json.load(open(sp_p)); C = json.load(open(c_p)); R = json.load(open(t_p))
pz = []; o = 0
for k, a, b, *_ in C["piezas"]: pz.append([k, a, b, o]); o += b - a
huecos = [(x["t1"], y["t0"]) for x, y in zip(R, R[1:]) if y["t0"] - x["t1"] > MX]
def fuente(t):
    for i, (k, a, b, o0) in enumerate(pz):
        if o0 <= t <= o0 + (b - a) + 1e-6: return i, a + t - o0
    return None, None
cortes = []  # (k, s0, s1): quitar de la fuente k entre s0 y s1
for g0, g1 in huecos:
    q = (g1 - g0 - DJ) / 2; i0, s0 = fuente(g0 + DJ / 2); i1, s1 = fuente(g1 - DJ / 2)
    if i0 is None or i1 is None or q <= 0: continue
    if i0 == i1: cortes.append((pz[i0][0], s0, s1))
    else: cortes.append((pz[i0][0], s0, None)); cortes.append((pz[i1][0], None, s1))
T = sp["tramos"]; n = 0
for k, s0, s1 in cortes:
    for j, tr in enumerate(T):
        if tr[0] != k: continue
        a, b = tr[1], tr[2]
        if s0 is not None and s1 is not None and a <= s0 < s1 <= b and s0 - a < 0.3:  # hueco al inicio del tramo
            tr[1] = round(s1, 3); n += 1; break
        if s0 is not None and s1 is not None and a <= s0 < s1 <= b and b - s1 < 0.3:  # hueco al final
            tr[2] = round(s0, 3); n += 1; break
        if s0 is not None and s1 is not None and a < s0 < s1 < b:
            T[j:j + 1] = [[k, a, round(s0, 3), 1], [k, round(s1, 3), b, 1]]; n += 1; break
        if s1 is None and a < s0 < b and b - s0 < 1.5: tr[2] = round(s0, 3); n += 1; break
        if s0 is None and a < s1 < b and s1 - a < 1.5: tr[1] = round(s1, 3); n += 1; break
for it in sp.get("insertos", []):  # que el ancla del inserto siga dentro de un tramo
    if not any(t[0] == it["fuente"] and t[1] <= it["t"] < t[2] for t in T):
        it["t"] = min((t[1] for t in T if t[0] == it["fuente"] and t[1] > it["t"]), default=it["t"])
json.dump(sp, open(sp_p, "w"), indent=1); print(n)
