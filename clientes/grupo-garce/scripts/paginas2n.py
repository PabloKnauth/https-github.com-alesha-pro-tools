"""Páginas de tipografía de dos niveles (estilo de las referencias de bienes raíces).
Uso: python3 paginas2n.py palabras.json guion.txt salida.json
guion.txt = el texto corregido con marcas:
  *Palabra*      -> clave (fuente gruesa, grande)
  _palabra_      -> acento (serif itálica) — solo dentro de [ ]
  ~palabra       -> se dice pero no se muestra
  [ ... ]        -> grupo: una página con líneas (antes de la clave / clave / después)
fuera de [ ] cada palabra es su propia página (corte seco), como en la referencia.
Los tiempos salen de Whisper alineando por secuencia (difflib), así el texto mostrado puede corregir lo que oyó Whisper.
"""
import json, re, sys, difflib, unicodedata

LEAD = 0.05     # la página entra un poco antes que la palabra
HOLD = 0.35     # tras la última palabra de un tramo antes de un silencio
GAP = 0.6       # silencio que deja la pantalla vacía


def norm(w):
    w = unicodedata.normalize("NFD", w.lower()); w = "".join(c for c in w if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9ñ]", "", w)


def tokens(guion):
    s = guion.replace("[", " [ ").replace("]", " ] ")
    out = []; grp = None; ng = 0; key = alt = False
    for raw in s.split():
        if raw == "[": grp = ng; ng += 1; continue
        if raw == "]": grp = None; continue
        hid = raw.startswith("~"); r = raw.lstrip("~")
        core = r.strip(",.?!¿¡;:")
        if core.startswith("*"): key = True
        if core.startswith("_"): alt = True
        t = {"text": r.replace("*", "").replace("_", ""), "key": key, "alt": alt, "hid": hid, "g": grp}
        if core.endswith("*"): key = False
        if core.endswith("_"): alt = False
        if t["text"]: out.append(t)
    return out


def alinear(W, T):
    a = [norm(w[2]) for w in W]; b = [norm(t["text"]) for t in T]
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "equal" or (op == "replace" and i2 - i1 == j2 - j1):
            for k in range(j2 - j1): T[j1 + k]["t0"], T[j1 + k]["t1"] = W[i1 + k][0], W[i1 + k][1]
        elif op in ("replace", "insert"):
            if i2 > i1: t0, t1 = W[i1][0], W[i2 - 1][1]
            else:
                t0 = W[i1 - 1][1] if i1 > 0 else 0; t1 = W[i1][0] if i1 < len(W) else t0 + 0.3; t1 = max(t1, t0 + 0.05)
            n = j2 - j1
            for k in range(n): T[j1 + k]["t0"] = t0 + (t1 - t0) * k / n; T[j1 + k]["t1"] = t0 + (t1 - t0) * (k + 1) / n
            if op == "replace": print(f"  ≠ {' '.join(w[2] for w in W[i1:i2])}  ->  {' '.join(t['text'] for t in T[j1:j2])}")
        # delete: Whisper oyó algo que el guion no tiene -> no se muestra
    falt = [t["text"] for t in T if "t0" not in t]
    assert not falt, falt
    return T


def paginas(T):
    P = []; i = 0
    while i < len(T):
        t = T[i]
        if t["g"] is None:
            if not t["hid"]:
                P.append({"t0": t["t0"], "t1": t["t1"], "words": [t]})
            i += 1; continue
        g = t["g"]; ws = []
        while i < len(T) and T[i]["g"] == g: ws.append(T[i]); i += 1
        P.append({"t0": ws[0]["t0"], "t1": ws[-1]["t1"], "words": [w for w in ws if not w["hid"]], "grupo": True})
    out = []
    for k, p in enumerate(P):
        nxt = P[k + 1]["t0"] if k + 1 < len(P) else None
        t0 = max(0, p["t0"] - LEAD)
        t1 = p["t1"] + HOLD if (nxt is None or nxt - p["t1"] > GAP) else nxt - LEAD
        ws = p["words"]
        if p.get("grupo"):
            ki = [j for j, w in enumerate(ws) if w["key"]]
            if ki:
                a, b = ki[0], ki[-1]
                lines = [ws[:a], ws[a:b + 1], ws[b + 1:]]
            else:
                lines = [ws]
        else:
            lines = [ws]
        R = lambda w: {"t0": round(t0, 3), "t1": round(t1, 3), "text": w["text"], **({"key": True} if w["key"] else {}), **({"alt": True} if w["alt"] else {})}
        out.append({"t0": round(t0, 3), "t1": round(t1, 3), "lines": [[R(w) for w in l] for l in lines if l]})
    return out


if __name__ == "__main__":
    W = json.load(open(sys.argv[1])); g = open(sys.argv[2]).read()
    T = alinear(W, tokens(g))
    P = paginas(T)
    json.dump(P, open(sys.argv[3], "w"), ensure_ascii=False, indent=0)
    print(len(P), "páginas;", sum(1 for p in P if len(p["lines"]) > 1), "de dos niveles")
