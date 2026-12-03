"""Efectos de sonido, música y sonoridad de una referencia.
Detecta cada efecto (whoosh, pop, golpe/hit, ding, destello, subida/riser, tecleo, otro), su instante, nivel relativo a la
voz y su relación con los cortes; agrupa repetidos y extrae una biblioteca WAV (formato pinky_lib: index.json con
dur, peak_at, rms_db, uso, clase) para reutilizar EXACTAMENTE los sonidos de la referencia.
Uso: python3 sonido.py video.mp4 salida.json [--palabras words.json] [--cortes cc.json] [--biblioteca dir]
"""
import argparse, json, os
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfiltfilt, find_peaks
from comun import probe, audio, loudness, save_json, separar_voz

SR = 44100
HOP = 240  # 5 ms


def bandenv(x, lo, hi):
    if lo and hi: sos = butter(4, [lo, hi], btype="band", fs=SR, output="sos")
    elif lo: sos = butter(4, lo, btype="high", fs=SR, output="sos")
    else: sos = butter(4, hi, btype="low", fs=SR, output="sos")
    y = sosfiltfilt(sos, x)
    n = len(y) // HOP
    return 10 * np.log10((y[:n * HOP].reshape(n, HOP) ** 2).mean(1) + 1e-12)


def voz_mask(n, palabras, pad=0.06):
    m = np.zeros(n, bool)
    for w in palabras or []:
        a, b = int((w[0] - pad) * SR / HOP), int((w[1] + pad) * SR / HOP)
        m[max(0, a):max(0, min(n, b))] = True
    return m


def rasgos(x, t0, t1):
    """Rasgos de un evento en [t0, t1] (s)."""
    import librosa
    seg = x[max(0, int(t0 * SR)):int(t1 * SR)]
    if len(seg) < 512: return None
    S = np.abs(librosa.stft(seg, n_fft=2048, hop_length=256)) + 1e-9
    f = librosa.fft_frequencies(sr=SR, n_fft=2048)
    e = S.sum(0); k = int(np.argmax(e))
    cen = float((f[:, None] * S).sum(0)[k] / S[:, k].sum())
    flat = float(np.exp(np.log(S[:, k]).mean()) / S[:, k].mean())
    # tonalidad: pico espectral dominante sobre la mediana (dB), media sobre la cola
    tail = S[:, k:k + 20].mean(1)
    peak_db = float(20 * np.log10(tail.max() / np.median(tail)))
    f0 = float(f[int(np.argmax(tail))])
    env = 20 * np.log10(e / e.max())
    above = np.where(env > -20)[0]
    dur = (above[-1] - above[0] + 1) * 256 / SR if len(above) else 0
    att = (k - above[0]) * 256 / SR if len(above) else 0
    lo = float(S[f < 150].sum() / S.sum()); hi = float(S[f > 5000].sum() / S.sum())
    # pendiente del centroide (subidas: el tono/ruido sube) en la parte previa al pico
    cens = (f[:, None] * S).sum(0) / S.sum(0)
    slope = float(np.polyfit(np.arange(k + 1), cens[:k + 1], 1)[0] * SR / 256) if k >= 4 else 0.0
    return {"centroide_hz": round(cen, 0), "planitud": round(flat, 3), "tonal_db": round(peak_db, 1), "f_pico_hz": round(f0, 0),
            "dur_s": round(dur, 3), "ataque_s": round(att, 3), "graves": round(lo, 3), "agudos": round(hi, 3),
            "pendiente_centroide_hz_s": round(slope, 0)}


def clasificar(r):
    """Reglas calibradas con efectos reales (pinky_lib: whooshes, riser, sparkle de anuncios; pop, ding, cash, tecleo).
    whoosh: ruido que crece y cuyo brillo SUBE rápido; riser: ataque largo (>0.6 s); ding: tono puro de ataque instantáneo;
    pop: muy corto; golpe: graves con ataque seco; destello: agudo, brillante, sin subida."""
    if r is None: return "otro"
    if r["dur_s"] > 0.7 and r["ataque_s"] > 0.55 and r["pendiente_centroide_hz_s"] > 0: return "riser"
    if r["graves"] > 0.4 and r["ataque_s"] < 0.06 and r["centroide_hz"] < 1500: return "golpe"
    if r["tonal_db"] > 45 and r["ataque_s"] < 0.03 and r["dur_s"] > 0.18 and r["f_pico_hz"] > 700: return "ding"
    if r["dur_s"] > 0.15 and r["pendiente_centroide_hz_s"] > 15000 and r["planitud"] > 0.15: return "whoosh"
    if r["dur_s"] < 0.16 and r["ataque_s"] < 0.05: return "pop"
    if 0.06 < r["ataque_s"] < 0.5 and 0.25 < r["dur_s"] < 1.3 and (r["pendiente_centroide_hz_s"] > 5000 or r["planitud"] > 0.25): return "whoosh"
    if r["centroide_hz"] > 5000 and r["agudos"] > 0.3 and r["dur_s"] > 0.2: return "destello"
    return "otro"


def tecleo(on_t):
    """Rachas de transitorios regulares (8-16 por segundo durante >= 0.6 s) = tecleo."""
    out = []; i = 0; on_t = sorted(on_t)
    while i < len(on_t):
        j = i
        while j + 1 < len(on_t) and 0.04 < on_t[j + 1] - on_t[j] < 0.4: j += 1
        if j - i >= 4 and on_t[j] - on_t[i] >= 0.5 and (j - i) / (on_t[j] - on_t[i]) >= 3: out.append([round(on_t[i], 3), round(on_t[j], 3)]); i = j + 1
        else: i += 1
    return out


def huella(x, t0, t1):
    """Huella de un sonido: forma espectral (log-mel medio, 40 bandas) + envolvente temporal (24 pasos), z-normalizadas."""
    import librosa
    seg = x[max(0, int(t0 * SR)):int(t1 * SR)]
    if len(seg) < 2048: seg = np.pad(seg, (0, 2048 - len(seg)))
    M = librosa.power_to_db(librosa.feature.melspectrogram(y=seg, sr=SR, n_fft=2048, hop_length=256, n_mels=40) + 1e-10)
    shape = M.mean(1); env = M.max(0)
    env = np.interp(np.linspace(0, len(env) - 1, 24), np.arange(len(env)), env)
    z = lambda v: (v - v.mean()) / (v.std() + 1e-6)
    v = np.concatenate([z(shape), 0.7 * z(env), [np.log(max(t1 - t0, 0.02)) * 2]])
    return v / (np.linalg.norm(v) + 1e-9)


def musica(x, palabras, dur, v=None):
    """¿Hay cama musical? nivel en huecos sin voz relativo a la voz + regularidad rítmica; BPM."""
    import librosa
    n = len(x) // HOP
    rms = 10 * np.log10((x[:n * HOP].reshape(n, HOP) ** 2).mean(1) + 1e-12)
    vm = voz_mask(n, palabras, 0.1)
    voz = np.percentile(rms[vm], 70) if vm.any() else np.percentile(rms, 90)
    gaps = rms[~vm] if (~vm).sum() > 50 else rms
    bed = float(np.median(gaps) - voz)
    y = librosa.resample(x, orig_sr=SR, target_sr=22050)
    oenv = librosa.onset.onset_strength(y=y, sr=22050)
    tempo, beats = librosa.beat.beat_track(onset_envelope=oenv, sr=22050)
    ac = librosa.autocorrelate(oenv - oenv.mean()); ac /= ac[0] + 1e-9
    per = int(round(60 / float(np.atleast_1d(tempo)[0]) * 22050 / 512))
    reg = float(ac[per]) if 0 < per < len(ac) else 0.0
    chroma = librosa.feature.chroma_cqt(y=y, sr=22050)
    estab = float(np.mean(np.std(chroma, 1)))  # variación de la armonía (informativa)
    hay = bed > -30 and reg > 0.3
    return {"hay_musica": bool(hay), "nivel_huecos_vs_voz_db": round(bed, 1), "bpm": round(float(np.atleast_1d(tempo)[0]), 1),
            "regularidad": round(reg, 2), "tonalidad_estable": round(estab, 2)}


def detectar(x, rel=14, piso_rel=48):
    """Eventos sobre el audio SIN voz: subida sobre el piso local (percentil 20 de 1 s) en banda completa y agudos."""
    n = len(x) // HOP
    E = 10 * np.log10((x[:n * HOP].reshape(n, HOP) ** 2).mean(1) + 1e-12)
    Eh = bandenv(x, 4000, None)
    from scipy.ndimage import percentile_filter
    w = int(1.0 * SR / HOP)
    fl = percentile_filter(E, 20, size=w)
    nov = np.maximum(E - fl, Eh - percentile_filter(Eh, 20, size=w))
    nov = np.where(E > E.max() - piso_rel, nov, 0)
    # suavizado 15 ms para no partir un whoosh en varios picos
    nov = np.convolve(nov, np.ones(3) / 3, "same")
    pk, _ = find_peaks(nov, height=rel, distance=int(0.09 * SR / HOP), prominence=8)
    ev = []
    for p in pk:
        # el máximo de energía cerca del pico de novedad
        q = p + int(np.argmax(E[p:p + int(0.06 * SR / HOP)]))
        # límites: donde la energía cae a piso local + 6 dB (o 30 dB bajo el pico), sin cruzar otro pico más fuerte
        lim = lambda i: max(fl[i] + 6, E[q] - 30)
        a = q
        while a > 0 and E[a - 1] > lim(a - 1) and q - a < int(2.0 * SR / HOP) and E[a - 1] <= E[q] + 1: a -= 1
        b = q
        while b < n - 1 and E[b + 1] > lim(b + 1) and b - q < int(2.5 * SR / HOP): b += 1
        ev.append((a * HOP / SR, q * HOP / SR, b * HOP / SR, float(nov[p]), float(E[q])))
    # unir eventos solapados (cola de uno = otro pico del mismo sonido)
    out = []
    for e in ev:
        if out and e[0] < out[-1][2] - 0.02 and e[3] < out[-1][3] + 6 and e[1] - out[-1][1] < 0.25:
            o = out[-1]; out[-1] = (o[0], o[1] if o[4] >= e[4] else e[1], max(o[2], e[2]), max(o[3], e[3]), max(o[4], e[4]))
        else: out.append(e)
    return out


def analizar(path, palabras=None, cortes=None, biblioteca=None, sin_separar=False):
    meta = probe(path)
    if sin_separar:
        x = audio(path, SR); v = None
    else:
        vs, rs = separar_voz(path)
        x = rs.mean(0).astype(np.float32); v = vs.mean(0).astype(np.float32)
    n = len(x) // HOP
    Ev = 10 * np.log10((v[:n * HOP].reshape(n, HOP) ** 2).mean(1) + 1e-12) if v is not None else None
    voz_ref = float(np.percentile(Ev, 90)) if Ev is not None else None
    ev = []
    for t0, tp, t1, fz, ep in detectar(x):
        r = rasgos(x, t0, t1 + 0.02)
        c = clasificar(r)
        k = int(tp * SR / HOP)
        e = {"t": round(t0, 3), "t_pico": round(tp, 3), "t_fin": round(t1, 3), "clase": c, "fuerza_db": round(fz, 1),
             "nivel_db": round(ep, 1)}
        if Ev is not None:
            e["nivel_vs_voz_db"] = round(ep - voz_ref, 1)
            e["voz_encima_db"] = round(float(Ev[max(0, k - 4):k + 5].max() - voz_ref), 1)
        ev.append({**e, **(r or {})})
    for e in ev:  # candidatos débiles sin clase clara: ruidos de manejo, respiraciones o fugas de la separación
        e["dudoso"] = e["clase"] == "otro" and e["fuerza_db"] < 24
    pops = [e["t_pico"] for e in ev if e.get("dur_s", 1) < 0.25 and e["clase"] in ("pop", "otro")]
    teclas = tecleo(pops)
    for a, b in teclas:
        for e in ev:
            if a - 0.01 <= e["t_pico"] <= b + 0.01 and e.get("dur_s", 1) < 0.25 and e["clase"] in ("pop", "otro"): e["clase"] = "tecleo"; e["dudoso"] = False
    if cortes:
        ct = [c["t"] for c in cortes]
        for e in ev:
            d = min((e["t_pico"] - c for c in ct), key=abs) if ct else None
            e["corte_cercano_ms"] = None if d is None else int(round(d * 1000))
    hs = [huella(x, e["t"], max(e["t_fin"], e["t"] + 0.3)) for e in ev]
    grupo = [-1] * len(ev); g = 0
    for i in range(len(ev)):
        if grupo[i] >= 0: continue
        grupo[i] = g
        for j in range(i + 1, len(ev)):
            if grupo[j] < 0 and float(hs[i] @ hs[j]) > 0.82: grupo[j] = g
        g += 1
    for e, k in zip(ev, grupo): e["grupo"] = k
    # clase del grupo = la mayoritaria (informativa; cada evento conserva la suya)
    for k in set(grupo):
        cs = [e["clase"] for e in ev if e["grupo"] == k]
        for e in ev:
            if e["grupo"] == k: e["clase_grupo"] = max(set(cs), key=cs.count)
    conteo = {}
    for e in ev: conteo[e["clase"]] = conteo.get(e["clase"], 0) + 1
    out = {"eventos": ev, "tecleo": teclas, "conteo": conteo, "sonidos_distintos": g,
           "por_10s": round(len(ev) * 10 / meta["duration"], 2),
           "nivel_efectos_vs_voz_db": round(float(np.median([e["nivel_vs_voz_db"] for e in ev])), 1) if ev and Ev is not None else None,
           "musica": musica(x if v is None else x, palabras, meta["duration"]), "sonoridad": loudness(path)}
    if cortes:
        cerca = [e for e in ev if e.get("corte_cercano_ms") is not None and abs(e["corte_cercano_ms"]) < 150]
        out["efectos_en_cortes"] = {"frac_cortes_con_efecto": round(len({min(cortes, key=lambda c: abs(c['t'] - e['t_pico']))['t'] for e in cerca}) / max(1, len(cortes)), 2),
                                    "clase_tipica": max(set(e["clase"] for e in cerca), key=lambda c: sum(1 for e in cerca if e["clase"] == c)) if cerca else None,
                                    "desfase_tipico_ms": int(np.median([e["corte_cercano_ms"] for e in cerca])) if cerca else None}
    if biblioteca: out["biblioteca"] = extraer(x, ev, grupo, biblioteca)
    return out


def extraer(x, ev, grupo, d, por_clase=3):
    """Un WAV por grupo (la instancia más limpia: menos voz encima, más fuerte); como mucho `por_clase` grupos por clase,
    los más usados. Sin candidatos dudosos."""
    os.makedirs(d, exist_ok=True)
    idx = {}
    G = {}
    for e, g in zip(ev, grupo):
        if not e.get("dudoso"): G.setdefault(g, []).append(e)
    orden = sorted(G, key=lambda k: (-len(G[k]), -max(e["fuerza_db"] for e in G[k])))
    usados = {}
    for k in orden:
        cand = G[k]
        cl = max(set(e["clase"] for e in cand), key=lambda c: sum(1 for e in cand if e["clase"] == c))
        if usados.get(cl, 0) >= por_clase: continue
        usados[cl] = usados.get(cl, 0) + 1
        best = min(cand, key=lambda e: (e.get("voz_encima_db", -99) > -12, -e["fuerza_db"]))
        a, b = max(0, best["t"] - 0.03), best["t_fin"] + 0.12
        seg = x[int(a * SR):int(b * SR)].copy()
        if len(seg) < 200: continue
        fade = min(len(seg) // 4, int(0.01 * SR)); seg[:fade] *= np.linspace(0, 1, fade); seg[-fade * 3:] *= np.linspace(1, 0, fade * 3)
        name = f"ref_{cl}_{usados[cl]}"
        wavfile.write(os.path.join(d, name + ".wav"), SR, (seg / max(1e-6, np.abs(seg).max()) * 0.89).astype(np.float32))
        rms = 20 * np.log10(np.sqrt((seg ** 2).mean()) / max(1e-6, np.abs(seg).max()) * 0.89 + 1e-9)
        idx[name] = {"clase": cl, "dur": round(b - a, 3), "peak_at": round(best["t_pico"] - a, 3), "rms_db": round(float(rms), 1),
                     "usos": len(cand), "voz_encima_db": best.get("voz_encima_db"),
                     "uso": f"{cl} de la referencia (t={best['t_pico']}s, usado {len(cand)} veces)"}
    json.dump(idx, open(os.path.join(d, "index.json"), "w"), ensure_ascii=False, indent=1)
    return idx


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("video"); ap.add_argument("salida")
    ap.add_argument("--palabras"); ap.add_argument("--cortes"); ap.add_argument("--biblioteca")
    ap.add_argument("--sin-separar", action="store_true", help="no separar la voz (referencia sin voz o música sola)")
    a = ap.parse_args()
    pal = json.load(open(a.palabras)) if a.palabras else None
    cc = json.load(open(a.cortes))["cortes"] if a.cortes else None
    r = analizar(a.video, pal, cc, a.biblioteca, a.sin_separar)
    save_json(r, a.salida)
    print(json.dumps({k: r[k] for k in ("conteo", "por_10s", "nivel_efectos_vs_voz_db", "sonidos_distintos", "musica", "sonoridad", "tecleo")}, ensure_ascii=False))
    if "efectos_en_cortes" in r: print(r["efectos_en_cortes"])
