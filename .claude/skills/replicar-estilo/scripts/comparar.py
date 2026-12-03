"""Compara el render con la referencia usando las MISMAS mediciones y da una tabla de diferencias con tolerancias.
Uso: python3 comparar.py ref/analisis.json render.mp4 carpeta_salida [--palabras palabras_render.json] [--ref-video ref.mp4]
Escribe comparacion.json y lado_a_lado.jpg (referencia | render en momentos equivalentes de subtítulo).
"""
import argparse, json, os
import numpy as np
from comun import probe, transcribe, save_json, frame_at, sheet
import cortes_camara, subtitulos, sonido


def dcol(a, b):
    if not a or not b: return None
    A = np.array([int(a[i:i + 2], 16) for i in (1, 3, 5)]); B = np.array([int(b[i:i + 2], 16) for i in (1, 3, 5)])
    return float(np.linalg.norm(A - B))


def fila(nombre, ref, ren, tol, tipo="abs"):
    if ref is None or ren is None: ok = ref == ren; d = None
    elif tipo == "color": d = dcol(ref, ren); ok = d is not None and d <= tol
    elif tipo == "igual": d = None; ok = ref == ren
    elif tipo == "rel": d = abs(ren - ref) / max(abs(ref), 1e-6); ok = d <= tol
    else: d = abs(ren - ref); ok = d <= tol
    return {"aspecto": nombre, "referencia": ref, "render": ren, "dif": None if d is None else round(d, 3), "tolerancia": tol, "ok": bool(ok)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("analisis"); ap.add_argument("render"); ap.add_argument("salida")
    ap.add_argument("--palabras"); ap.add_argument("--ref-video")
    a = ap.parse_args()
    os.makedirs(a.salida, exist_ok=True)
    R = json.load(open(a.analisis))
    meta = probe(a.render)
    pal = json.load(open(a.palabras)) if a.palabras else transcribe(a.render)
    C = cortes_camara.analizar(a.render, meta)
    P = subtitulos.analizar(a.render, meta, pal, recortes=os.path.join(a.salida, "recortes"))
    S = subtitulos.resumen(P, meta)
    SO = sonido.analizar(a.render, pal, C["cortes"])
    RS = R["subtitulos"]["resumen"]; RC = R["camara"]; RSO = R["sonido"]
    T = [
        fila("subtítulos: hay", RS.get("hay_subtitulos"), S.get("hay_subtitulos"), None, "igual"),
        fila("subtítulos: altura (y centro, norm)", RS.get("y_centro_norm"), S.get("y_centro_norm"), 0.02),
        fila("subtítulos: alto de línea (norm)", RS.get("alto_linea_norm"), S.get("alto_linea_norm"), 0.12, "rel"),
        fila("subtítulos: ancho máx (norm)", RS.get("ancho_max_norm"), S.get("ancho_max_norm"), 0.12, "rel"),
        fila("subtítulos: palabras por página", (RS.get("palabras_por_pagina") or {}).get("mediana"), (S.get("palabras_por_pagina") or {}).get("mediana"), 0.5),
        fila("subtítulos: mayúsculas", RS.get("mayusculas"), S.get("mayusculas"), None, "igual"),
        fila("subtítulos: color relleno", RS.get("relleno"), S.get("relleno"), 30, "color"),
        fila("subtítulos: color resaltado", RS.get("resaltado"), S.get("resaltado"), 35, "color"),
        fila("subtítulos: modo de resaltado", RS.get("modo_resaltado"), S.get("modo_resaltado"), None, "igual"),
        fila("subtítulos: caja", RS.get("caja"), S.get("caja"), None, "igual"),
        fila("subtítulos: contorno", bool(RS.get("contorno")), bool(S.get("contorno")), None, "igual"),
        fila("subtítulos: detrás de la persona", RS.get("detras_de_persona"), S.get("detras_de_persona"), None, "igual"),
        fila("subtítulos: duración de página (s)", RS.get("duracion_pagina_s"), S.get("duracion_pagina_s"), 0.3),
        fila("ritmo: cortes por 10 s", RC["resumen"]["cortes_por_10s"], C["resumen"]["cortes_por_10s"], 0.35, "rel"),
        fila("cámara: frac. cortes con cambio de encuadre",
             round(sum(1 for c in RC["cortes"] if c.get("zoom_relativo") and abs(np.log(c["zoom_relativo"])) > 0.03) / max(1, len(RC["cortes"])), 2),
             round(sum(1 for c in C["cortes"] if c.get("zoom_relativo") and abs(np.log(c["zoom_relativo"])) > 0.03) / max(1, len(C["cortes"])), 2), 0.25),
        fila("cámara: movimientos de zoom por 10 s",
             round(sum(len(s["movimientos_zoom"]) for s in RC["tomas"]) * 10 / R["formato"]["duration"], 2),
             round(sum(len(s["movimientos_zoom"]) for s in C["tomas"]) * 10 / meta["duration"], 2), 0.4, "rel"),
        fila("cámara: destellos", len(RC["destellos"]), len(C["destellos"]), max(1, len(RC["destellos"]) * 0.3)),
        fila("sonido: efectos por 10 s", RSO["por_10s"], SO["por_10s"], 0.35, "rel"),
        fila("sonido: nivel efectos vs voz (dB)", RSO.get("nivel_efectos_vs_voz_db"), SO.get("nivel_efectos_vs_voz_db"), 3),
        fila("sonido: música", RSO["musica"]["hay_musica"], SO["musica"]["hay_musica"], None, "igual"),
        fila("sonido: LUFS", RSO["sonoridad"].get("lufs"), SO["sonoridad"].get("lufs"), 1.0),
        # true peak es un techo: quedar por debajo no cambia el estilo; solo falla si lo supera
        {**fila("sonido: true peak (techo)", RSO["sonoridad"].get("true_peak"), SO["sonoridad"].get("true_peak"), 0.3),
         "ok": SO["sonoridad"].get("true_peak", 0) <= RSO["sonoridad"].get("true_peak", 0) + 0.3},
    ]
    ok = sum(r["ok"] for r in T)
    save_json({"puntaje": f"{ok}/{len(T)}", "tabla": T, "render": {"subtitulos": S, "camara": C["resumen"], "sonido": {k: SO[k] for k in ("conteo", "por_10s", "musica", "sonoridad")}}},
              os.path.join(a.salida, "comparacion.json"))
    for r in T: print(("✓ " if r["ok"] else "✗ ") + f"{r['aspecto']}: ref {r['referencia']} | render {r['render']}" + (f" (dif {r['dif']})" if r["dif"] is not None else ""))
    print(f"PUNTAJE {ok}/{len(T)}")
    if a.ref_video:
        rm = probe(a.ref_video)
        rp = [p for p in R["subtitulos"]["paginas"] if p["es_subtitulo"]][:8]
        yp = [p for p in P if p["es_subtitulo"]][:8]
        ims, lab = [], []
        for x, y in zip(rp, yp):
            for v, m, p, n in ((a.ref_video, rm, x, "REF"), (a.render, meta, y, "RENDER")):
                f = frame_at(v, (p["t0"] + p["t1"]) / 2, width=270, meta=m)
                if f is not None: ims.append(f); lab.append(f"{n} {p['texto'][:18]}")
        sheet(ims, 4, os.path.join(a.salida, "lado_a_lado.jpg"), 220, lab)


if __name__ == "__main__":
    main()
