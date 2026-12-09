"""Arma un clip editado a partir de tramos buenos (quita trabas/repeticiones) y acorta pausas largas.
Uso: python3 cortar.py spec.json
spec: {"salida": "...mp4", "fuentes": {"a": {"clip": "...MOV", "words": "...json"}},
       "tramos": [["a", t0, t1], ...], "pausa_max": 0.45, "pausa_deja": 0.22,
       "insertos": [{"clip": "stock.MOV", "ss": 0.3, "dur": 2.0, "fuente": "a", "t": 2.4}]}  # imagen de apoyo sobre la voz
Cada borde se ajusta al punto más silencioso a ±0.12 s. Las pausas > pausa_max dentro de un tramo se acortan a pausa_deja
solo si el hueco es silencio de verdad (energía < piso + 6 dB), porque Whisper marca huecos falsos.
Imagen: LUT HLG->SDR del iPhone (no cambia la luz), 1080x1920 lanczos, CRF 6. Audio: cruces de 12 ms.
"""
import json, subprocess, sys, os
import numpy as np
sys.path.insert(0, "/home/user/https-github.com-alesha-pro-tools/.claude/skills/replicar-estilo/scripts")
from comun import probe, hdr_filter, audio

LUT = "/home/user/https-github.com-alesha-pro-tools/mi-reel/sfx/luts/iphone_hlg2sdr.cube"
SR = 16000


def rms_db(y, sr=SR, win=0.01):
    n = int(sr * win); k = len(y) // n
    r = np.sqrt((y[:k * n].reshape(k, n) ** 2).mean(1) + 1e-12)
    return 20 * np.log10(r)


def quieto(db, t, rad=0.12, win=0.01):
    i0 = max(0, int((t - rad) / win)); i1 = min(len(db), int((t + rad) / win) + 1)
    if i1 <= i0: return t
    seg = np.convolve(db[i0:i1], np.ones(3) / 3, mode="same")
    return (i0 + int(np.argmin(seg))) * win


def main():
    sp = json.load(open(sys.argv[1]))
    pmax = sp.get("pausa_max", 0.45); pdeja = sp.get("pausa_deja", 0.22)
    F = {}
    for k, f in sp["fuentes"].items():
        y = audio(f["clip"], SR); db = rms_db(y)
        W = json.load(open(f["words"])) if f.get("words") else []
        F[k] = dict(f, db=db, W=W, piso=float(np.percentile(db, 10)), meta=probe(f["clip"]))
    piezas = []
    for tr in sp["tramos"]:
        k, t0, t1 = tr[:3]; ex = sp.get("exacto") or (len(tr) > 3 and tr[3])  # 4º elemento: bordes exactos
        cr = tr[4] if len(tr) > 4 else None  # 5º: encuadre {"z","cx","cy"} recortado de la fuente (4K: acercar sin perder definición)
        S = F[k]; a, b = (t0, t1) if ex else (quieto(S["db"], t0), quieto(S["db"], t1))
        cur = a
        if sp.get("acortar", True):
            ws = [w for w in S["W"] if w[0] >= a - 0.05 and w[1] <= b + 0.05]
            for w1, w2 in zip(ws, ws[1:]):
                g0, g1 = w1[1], w2[0]
                if g1 - g0 <= pmax: continue
                i0, i1 = int((g0 + 0.06) / 0.01), int((g1 - 0.06) / 0.01)
                if i1 <= i0: continue
                if np.percentile(S["db"][i0:i1], 90) > S["piso"] + 6: continue  # hay voz/sonido: hueco falso
                c0 = g0 + pdeja / 2; c1 = g1 - pdeja / 2
                piezas.append((k, cur, c0, cr)); cur = c1
        piezas.append((k, cur, b, cr))
    piezas = [p for p in piezas if p[2] - p[1] > 0.05]
    dur = sum(p[2] - p[1] for p in piezas)
    print(f"{len(piezas)} piezas, {dur:.2f} s")
    # cada trozo se procesa solo (LUT + 1080x1920) y luego se unen: muchas entradas 4K a la vez agotan la memoria
    tmp = sp["salida"] + ".trozos"; os.makedirs(tmp, exist_ok=True)
    def pre(clip, a, d, out, con_audio=True, cr=None):
        hf = hdr_filter(probe(clip), LUT)
        if cr:  # recorte centrado en (cx, cy) de la fuente, con proporción 9:16 y sin salirse del cuadro
            z = cr["z"]; hf += (f"crop=w='trunc(min(iw,ih*9/16)/{z}/2)*2':h='trunc(min(iw,ih*9/16)/{z}*16/9/2)*2':"
                                f"x='max(0,min(iw-ow,{cr.get('cx',0.5)}*iw-ow/2))':y='max(0,min(ih-oh,{cr.get('cy',0.5)}*ih-oh/2))',")
        vf = f"{hf}scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,crop=1080:1920,fps=30,format=yuv420p"
        c = ["ffmpeg", "-y", "-v", "error", "-ss", f"{a:.4f}", "-t", f"{d:.4f}", "-i", clip, "-vf", vf, "-c:v", "libx264", "-crf", "6",
             "-preset", "fast", "-pix_fmt", "yuv420p", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709"]
        c += ["-c:a", "pcm_s16le"] if con_audio else ["-an"]
        subprocess.run(c + [out], check=True); return out
    pre_p = [pre(F[k]["clip"], a, b - a, f"{tmp}/p{j}.mov", cr=cr) for j, (k, a, b, cr) in enumerate(piezas)]
    pre_i = [pre(it["clip"], it["ss"], it["dur"], f"{tmp}/i{m}.mov", False) for m, it in enumerate(sp.get("insertos", []))]
    # filtro
    fc = []; xf = 0.012
    for j, (k, a, b, _) in enumerate(piezas):
        i = j
        fc.append(f"[{i}:v]setpts=PTS-STARTPTS,format=yuv420p[v{j}]")
        fc.append(f"[{i}:a]asetpts=PTS-STARTPTS,aresample=48000,afade=t=in:d={xf},afade=t=out:st={max(0,b-a-xf):.4f}:d={xf}[a{j}]")
    ins = sp.get("insertos", [])  # tomas de apoyo (stock) SOLO imagen sobre la voz: {"clip","ss","dur","fuente","t"}
    vout = "[v0c]" if ins else "[v]"
    fc.append("".join(f"[v{j}][a{j}]" for j in range(len(piezas))) + f"concat=n={len(piezas)}:v=1:a=1{vout}[a]")
    def a_salida(k, t):  # tiempo de la fuente -> tiempo del clip editado
        cum = 0.0
        for kk, a, b, _ in piezas:
            if kk == k and a <= t < b: return cum + t - a
            cum += b - a
        cum = 0.0  # cayó en una pausa recortada: al inicio del siguiente tramo de esa fuente
        for kk, a, b, _ in piezas:
            if kk == k and a > t: return cum
            cum += b - a
        raise SystemExit(f"inserto fuera de los tramos: {k} {t}")
    for m, it in enumerate(ins):
        i = len(piezas) + m; t = a_salida(it["fuente"], it["t"]); it["en"] = round(t, 3)
        nxt = "[v]" if m == len(ins) - 1 else f"[v{m+1}c]"
        fc.append(f"[{i}:v]setpts=PTS-STARTPTS+{t:.4f}/TB,format=yuv420p[ins{m}]")
        fc.append(f"[v{m}c][ins{m}]overlay=enable='between(t,{t:.4f},{t + it['dur'] - 0.001:.4f})':eof_action=pass{nxt}")
    fcp = sp["salida"] + ".filter"; open(fcp, "w").write(";\n".join(fc))
    cmd = ["ffmpeg", "-y", "-v", "error"]
    for f in pre_p + pre_i: cmd += ["-i", f]
    cmd += ["-filter_complex_script", fcp, "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-crf", "6", "-preset", "slow",
            "-pix_fmt", "yuv420p", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
            "-c:a", "pcm_s16le", sp["salida"]]
    subprocess.run(cmd, check=True)
    import shutil; shutil.rmtree(tmp, ignore_errors=True)  # trozos intermedios: ~600 MB por video
    json.dump({"piezas": piezas, "dur": dur, "insertos": ins}, open(sp["salida"] + ".cortes.json", "w"), indent=1)


if __name__ == "__main__":
    main()
