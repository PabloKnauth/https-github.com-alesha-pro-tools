"""Props + SFX events for YahirShop.tsx (estándar de edición de Yahir).
Usage: python3 yahir_specs.py <prep_dir> <video_public_path> <out_props.json> <out_events.json>
<prep_dir> is the output of pinky_prep.py (clip.mp4, words.json). Hard cuts are found by scene detection on the
clip itself, so the zoom changes land exactly on the cut frame (a jump cut + a change of framing reads as a
camera move instead of a jump). Anchors below are for video 1 ("3 cosas antes de pagar"); copy PLAN per video.
"""
import json, re, subprocess, sys

prep, video, out_props, out_ev = sys.argv[1:5]
words = json.load(open(f"{prep}/words.json"))
# Whisper mis-hearings checked against a second pass on the cleaned voice
FIX = {"esas": "estas"}
for w in words:
    b = re.sub(r"[^\wáéíóúñ]", "", w[2].lower())
    if b in FIX: w[2] = w[2].lower().replace(b, FIX[b])
for i, w in enumerate(words):  # "que no hace doble fácil" -> lo que dice: "que no se doble fácil"
    if w[2].lower() == "hace" and i + 1 < len(words) and words[i + 1][2].lower().startswith("doble"): w[2] = "se"

clip_dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f"{prep}/clip.mp4"],
                                capture_output=True, text=True).stdout)
sc = subprocess.run(["ffmpeg", "-hide_banner", "-i", f"{prep}/clip.mp4", "-vf", r"scale=180:-1,select='gt(scene\,0.1)',showinfo", "-an", "-f", "null", "-"],
                    capture_output=True, text=True).stderr
cuts = [float(x) for x in re.findall(r"pts_time:([0-9.]+)", sc)]

def bare(s): return re.sub(r"[^\wáéíóúñ0-9]", "", s.lower())
cursor = [0]
def at(word, end=False, nth=1):
    """time of the next occurrence of `word` after the previous anchor (keeps anchors in script order)"""
    k = cursor[0]; seen = 0
    while k < len(words):
        if bare(words[k][2]) == bare(word):
            seen += 1
            if seen == nth:
                cursor[0] = k; return round(words[k][1] if end else words[k][0], 3)
        k += 1
    raise SystemExit(f"no encuentro '{word}' después de {words[cursor[0]][2]}")

FACE = (50, 33); CAP = (50, 60)
Z = []
def z(t, s, pos, e): Z.append({"t": t, "s": s, "x": pos[0], "y": pos[1], "ease": e})
W = []; EV = {"whoosh": [], "pop": [], "hit": [], "sparkle": [], "riser": [], "type": []}

# --- plan (video 1) ---
z(0, 1.06, FACE, 0)
W.append({"type": "chip", "t0": 0.15, "t1": at("mejor") - 0.06, "text": "NO COMPRES SOLO POR EL LOGO"}); EV["pop"].append(0.15)
cursor[0] = 0; t_logo = at("logo"); z(t_logo - 0.15, 1.22, CAP, 0.5); EV["whoosh"].append(t_logo - 0.1)
t_tres = at("tres"); t_cosas = at("cosas"); t_antes = at("antes"); t_pagar = at("pagar.", end=True)
z(t_tres - 0.1, 1.2, FACE, 0.4)
t_uno = at("uno")
W.append({"type": "three", "t0": t_tres - 0.12, "t1": t_uno - 0.08, "marks": [t_tres, t_cosas, t_antes]}); EV["pop"].append(t_tres - 0.1)
EV["hit"] += [t_cosas, t_antes]
z(t_pagar - 0.2, 1.06, FACE, 0.35)
t_bord = at("bordado,"); z(t_bord - 0.1, 1.38, CAP, 0.5)
t_par = at("parejito"); t_hil = at("hilos"); t_rel = at("relleno.")
t_n2 = at("número")
W.append({"type": "tip", "t0": t_uno - 0.05, "t1": t_n2 - 0.06, "n": "01", "title": "BORDADO",
          "items": [{"t": t_par, "text": "Parejito"}, {"t": t_hil, "text": "Sin hilos sueltos"}, {"t": t_rel, "text": "Bien relleno"}]})
EV["pop"].append(t_uno - 0.05); EV["hit"] += [t_par, t_hil, t_rel]
z(t_hil, 1.12, (50, 46), 0.8)
z(t_n2 - 0.05, 1.2, FACE, 0.3)
t_vis = at("visera,"); z(t_vis - 0.05, 1.3, (50, 57), 0.45)
t_dob = at("doble"); t_reg = at("regresa"); z(t_reg, 1.05, FACE, 0.7)
t_n3 = at("número")
W.append({"type": "tip", "t0": t_n2 - 0.05, "t1": t_n3 - 0.06, "n": "02", "title": "VISERA",
          "items": [{"t": t_dob, "text": "No se dobla fácil"}, {"t": t_reg, "text": "Regresa a su forma"}]})
EV["pop"].append(t_n2 - 0.05); EV["hit"] += [t_dob, t_reg]
z(t_n3 - 0.05, 1.2, FACE, 0.3)
t_apr = at("apretada"); z(t_apr, 1.16, FACE, 0.3)
t_flo = at("flotando"); t_flo_e = at("flotando.", end=True); z(t_flo, 1.0, FACE, 0.45)
t_cada = at("cada")
W.append({"type": "meter", "t0": t_n3 - 0.05, "t1": t_cada - 0.05, "left": t_apr, "right": t_flo, "settle": t_flo_e + 0.05})
EV["pop"].append(t_n3 - 0.05); EV["whoosh"] += [t_apr, t_flo]; EV["hit"].append(t_flo_e + 0.1)
t_cal = at("calidad"); z(t_cal - 0.1, 1.22, CAP, 0.5)
t_llev = at("llevando.", end=True); z(t_llev - 0.3, 1.06, FACE, 0.5)
t_si = at("si")
W.append({"type": "quality", "t0": t_cal - 0.25, "t1": t_si - 0.06}); EV["pop"].append(t_cal - 0.25); EV["sparkle"].append(t_cal + 0.35)
t_exp = at("explico"); t_dif = at("diferencias"); z(t_dif, 1.0, FACE, 0.6)
t_asi = at("así")
W.append({"type": "chat", "t0": t_si - 0.05, "t1": t_asi - 0.06, "q": "¿Tienes duda?", "a": "Te explico sin rollo", "ta": t_exp})
EV["pop"] += [t_si - 0.05, t_exp]; EV["type"].append([t_si + 0.25, t_exp - 0.05])
z(t_asi, 1.14, FACE, 1.6)
TAIL = 1.4
dur = round(clip_dur + TAIL, 3)
W.append({"type": "recap", "t0": t_asi - 0.02, "t1": dur + 1, "rows": ["BORDADO", "VISERA", "AJUSTE"]})
EV["riser"].append(t_asi - 0.02); EV["hit"] += [t_asi + 0.25 + i * 0.22 for i in range(3)]

# fotos (video 1): defectos que NO debe tener la gorra (✗) y, al llegar al ajuste justo, gorras de la tienda (✓)
IMG = "yahir/img/"
PH = dict(side="r", y=500, w=340)  # pegado al borde: con zoom la cara llega a x≈670
W.append({"type": "photos", "t0": t_hil - 0.2, "t1": t_n2 - 0.06, "mode": "stack", "ok": False, "label": "HILOS SUELTOS",
          "items": [{"src": IMG + "mal_bordado.jpg", "t": t_hil - 0.2}], **PH})
W.append({"type": "photos", "t0": t_dob - 0.25, "t1": t_n3 - 0.06, "mode": "stack", "ok": False, "label": "VISERA DAÑADA",
          "items": [{"src": IMG + "mal_visera.jpg", "t": t_dob - 0.25}], **PH})
W.append({"type": "photos", "t0": t_apr - 0.3, "t1": t_flo - 0.08, "mode": "stack", "ok": False, "label": "MUY APRETADA",
          "items": [{"src": IMG + "apretada1.jpg", "t": t_apr - 0.3}, {"src": IMG + "apretada2.jpg", "t": t_apr + 0.15}], **{**PH, "side": "l", "w": 300}})  # lado "APRETADA" del medidor
W.append({"type": "photos", "t0": t_flo - 0.08, "t1": t_flo_e + 0.12, "mode": "stack", "ok": False, "label": "FLOTANDO",
          "items": [{"src": IMG + "flotando1.jpg", "t": t_flo - 0.08}, {"src": IMG + "flotando2.jpg", "t": t_flo + 0.25}], **PH})
# gancho: "…porque trae el LOGO que te gusta" -> logos de marcas con corazón a ambos lados; salen en "Mejor fíjate"
cursor[0] = 0; t_lg = at("logo"); t_gu = at("gusta."); t_me = at("mejor")
for side, src, tt in (("l", "logo_barbas.jpg", t_lg - 0.12), ("r", "logo_newera.jpg", t_lg + 0.2)):
    W.append({"type": "photos", "t0": tt, "t1": t_me - 0.06, "mode": "stack", "ok": True, "heart": True, "label": "",
              "items": [{"src": IMG + src, "t": tt, "fit": "contain"}], **{**PH, "side": side, "y": 250, "w": 260}})  # arriba: en el gancho la cara está alta
EV["pop"] += [t_lg - 0.12, t_lg + 0.2]; EV["hit"].append(t_gu)
EV["pop"] += [t_hil - 0.2, t_dob - 0.25, t_apr - 0.3, t_apr + 0.15, t_flo - 0.08, t_flo + 0.25]
t_ours = t_flo_e + 0.12; n_ours = 6; step = (t_si - 0.3 - t_ours) / n_ours
# repartidas a ambos lados de la persona: pares a la izquierda (con la etiqueta), impares a la derecha
for side, ks, lab in (("l", range(0, n_ours, 2), "ASÍ, PERFECTA"), ("r", range(1, n_ours, 2), "")):
    W.append({"type": "photos", "t0": t_ours + ks[0] * step, "t1": t_si - 0.06, "mode": "cycle", "ok": True, "label": lab,
              "items": [{"src": IMG + f"nuestra{k + 1}.jpg", "t": round(t_ours + k * step, 3), "fit": "contain"} for k in ks],
              **{**PH, "side": side, "w": 300 if side == "l" else PH["w"]}})
EV["sparkle"].append(t_ours + 0.1); EV["whoosh"] += [round(t_ours + k * step, 3) for k in range(1, n_ours)]

# hard cuts: alternate framing so every jump cut reads as a camera move
for k, c in enumerate(cuts):
    prev = [q for q in Z if q["t"] <= c]
    base = prev[-1] if prev else Z[0]
    s = base["s"] * (0.88 if base["s"] > 1.14 else 1.12)
    s = max(1.0, min(1.4, s))
    Z.append({"t": c, "s": round(s, 3), "x": base["x"], "y": base["y"], "ease": 0})
    EV["whoosh"].append(c)
Z.sort(key=lambda q: q["t"])
# definición: el original es 720p; zoom máximo ≈ 1.22 para no ablandar la imagen
ZOOM_GAIN = 0.6
for q in Z: q["s"] = round(1 + (q["s"] - 1) * ZOOM_GAIN, 3)
# a smooth move that started just before a cut would be cut off: keep the cut framing but let later moves continue

EV["whoosh"] = sorted(set(round(x, 3) for x in EV["whoosh"]))
EV["duration"] = dur; EV["music"] = False; EV["sfx_db"] = -21
json.dump({"video": video, "duration": dur, "clipDur": round(clip_dur, 3), "words": words, "zooms": Z, "widgets": W},
          open(out_props, "w"), ensure_ascii=False, indent=1)
json.dump(EV, open(out_ev, "w"), indent=1)
print(f"{len(cuts)} cortes {cuts}\n{len(Z)} movimientos de cámara, {len(W)} widgets, duración {dur}s")
