"""Animación stop-motion para pk_toy3d.py --anim: convierte cada plano del montaje en N cuadros (12 fps).

Por plano (plano.json) se puede añadir:
  "k": [{"t": 0..1, "ella": {...}, "el": {...}, "fr": {...}, "cam": [pos, mira, lente]}, ...]
       claves de la toma; números y listas se interpolan con suavizado, el resto (expr, tel, luz…) cambia en seco.
  "mov": 0.07   empuje de cámara automático hacia el punto de mira (fracción de la distancia) si no hay "cam" en "k"
  "orbita": 0.0 desplazamiento lateral de la cámara (m) a lo largo del plano
Por personaje: "flap": true (boca que habla), "salta": 0.05 (rebotes), "tiembla": 3 (grados de temblor).
Siempre: respiración, balanceo, cabeceo y parpadeo, cada personaje con su propia fase.
En montaje.json los enteros son índices de palabra de la voz y los decimales, segundos.
"""
import copy, math

def _T(x, W):
    return W[x]["s"] if isinstance(x, int) else float(x)

def _suave(u):
    return u * u * (3 - 2 * u)

def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) or (isinstance(v, list) and all(_num(x) for x in v))

def _lerp(a, b, u):
    if isinstance(a, list): return [_lerp(x, y, u) for x, y in zip(a, b)]
    return a + (b - a) * u

def _valor(pistas, t):
    """pistas: [(t, v)] ordenadas; interpola números y mantiene el resto."""
    prev = pistas[0]
    for nxt in pistas[1:]:
        if t < nxt[0]:
            if _num(prev[1]) and _num(nxt[1]) and nxt[0] > prev[0]:
                return _lerp(prev[1], nxt[1], _suave((t - prev[0]) / (nxt[0] - prev[0])))
            return prev[1]
        prev = nxt
    return prev[1]

def _aplicar_claves(base, claves, t):
    out = copy.deepcopy(base)
    for sec in ("ella", "el", "fr"):
        campos = {c for k in claves for c in k.get(sec, {})}
        for c in campos:
            pistas = [(k["t"], k[sec][c]) for k in claves if c in k.get(sec, {})]
            if c in base.get(sec, {}): pistas = [(0.0, base[sec][c])] + [p for p in pistas if p[0] > 0]
            out.setdefault(sec, {})[c] = _valor(sorted(pistas, key=lambda p: p[0]), t)
    cams = [(k["t"], k["cam"]) for k in claves if "cam" in k]
    if cams: out["cam"] = _valor([(0.0, base["cam"])] + [c for c in cams if c[0] > 0], t)
    return out

FLAP = {"habla": ["habla", "o", "habla", "sonrisa", "o", "habla"], "grito": ["grito", "o", "grito", "habla"]}

def _vida(d, ta, i, fase):
    if not d or d.get("ver", True) is False: return d
    d = dict(d)
    w = 2 * math.pi
    d["resp"] = 1 + 0.03 * math.sin(w * ta / 1.7 + fase)
    d["drot"] = d.get("drot", 0) + 3.0 * math.sin(w * ta / 2.3 + fase) + d.get("tiembla", 0) * math.sin(ta * 55 + fase)
    d["dz"] = d.get("dz", 0) + 0.01 * abs(math.sin(w * ta / 1.1 + fase)) + d.get("salta", 0) * abs(math.sin(w * ta * 2.2 + fase))
    cx, cy, cz = d.get("cab_d", (0, 0, 0))
    d["cab_d"] = (cx + 0.05 * math.sin(w * ta / 1.4 + fase), cy + 0.08 * math.sin(w * ta / 1.9 + fase * 2), cz + 0.06 * math.sin(w * ta / 2.6 + fase))
    ciclo = 2.7 + fase * 0.4
    d["parp"] = ((ta + fase) % ciclo) < 0.12
    if d.get("flap"):
        seq = FLAP.get(d.get("expr", "habla"), FLAP["habla"]); d["expr"] = seq[(i // 2) % len(seq)]
    return d

def cuadros(plano, montaje, voz, fps=12):
    W = voz["words"]; dur = voz["duration"] + montaje.get("final", 1.0)
    P = {p["id"]: p for p in plano}
    tomas = montaje["shots"]
    for j, (sid, ini, _o) in enumerate(tomas):
        s = _T(ini, W); e = _T(tomas[j + 1][1], W) if j + 1 < len(tomas) else dur
        n = max(2, int(math.ceil((e - s) * fps)) + 1)
        base = P[sid]; claves = base.get("k", [])
        def gen(i, base=base, claves=claves, s=s, n=n):
            u = i / (n - 1); ta = s + i / fps
            p = _aplicar_claves(base, claves, u)
            if not any("cam" in k for k in claves):
                pos, mira, lente = p["cam"]; m = p.get("mov", 0.07) * _suave(u)
                pos = [a + (b - a) * m for a, b in zip(pos, mira)]
                orb = p.get("orbita", 0.0) * (u - 0.5)
                dx, dy = mira[0] - pos[0], mira[1] - pos[1]; L = math.hypot(dx, dy) or 1
                pos = [pos[0] - dy / L * orb, pos[1] + dx / L * orb, pos[2]]
                p["cam"] = [pos, mira, lente]
            p["ella"] = _vida(p.get("ella", {}), ta, i, 0.0)
            p["el"] = _vida(p.get("el", {}), ta, i, 1.3)
            return p
        yield f"{j:02d}_{sid}", n, gen
