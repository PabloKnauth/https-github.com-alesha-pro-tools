"""Paco 925 v5 = estructura editorial v3 (PacoPlata3.tsx) + voz nueva (Higgsfield, Isabella) + guiones v4 +
Cadena Figaro Diamantada 7mm en 3D (modelo idéntico a la del catálogo) + fotos reales del catálogo con la pieza COMPLETA.

  python3 -I paco_specs5.py g1|g2|g3 voz.json paco4/voz/<g>.wav props.json [--offset 0.35]

voz.json: salida de paco4_alinear.py (una línea del guion = "sent"). Medios:
  paco5/media/  F*_ tomas Figaro (bg .mp4 + _fg.webm), G1_vitrina_figaro, C_figaro_* recortes, K_* fotos de catálogo/cliente
  paco3/media/  G3_vitrina_logo, P_muro_*, O_* (objetos)
Reglas del cliente (dic 2026): un solo dato por escena además de subtítulos; sin "número uno…"; marca "Paco 925".
"""
import json, re, unicodedata, argparse

ap = argparse.ArgumentParser()
ap.add_argument("guion"); ap.add_argument("voz"); ap.add_argument("wav"); ap.add_argument("out")
ap.add_argument("--offset", type=float, default=0.35)
a = ap.parse_args()
d = json.load(open(a.voz, encoding="utf-8"))
OFF = a.offset
W = [dict(w, w=w["w"].replace("…", "").strip() or w["w"], s=round(w["s"] + OFF, 3), e=round(w["e"] + OFF, 3)) for w in d["words"]]
DUR = round(d["duration"] + OFF + 1.6, 2)
M5, M3 = "paco5/media/", "paco3/media/"


def n(s):  # igual que norm() de PacoPlata3.tsx
    s = unicodedata.normalize("NFD", s.lower())
    return re.sub(r"[^a-z0-9.ñ]", "", "".join(c for c in s if unicodedata.category(c) != "Mn"))


def n2(s):
    s = n(s)
    return s.rstrip(".") if not s.startswith(".") else s.rstrip(".") or s


def A(word, after=0.0, end=False):
    for w in W:
        if w["s"] >= after - 0.01 and n2(w["w"]) == n2(word):
            return w["e"] if end else w["s"]
    raise SystemExit(f"ancla no encontrada: {word} después de {after}")


def L(k):  # inicio de la línea k del guion
    return min(w["s"] for w in W if w["sent"] == k)


P = {"voz": a.wav, "offset": OFF, "duration": DUR, "words": W, "scenes": [], "items": [], "chapters": [], "sfx": [], "keywords": [], "capY": []}
S, I, X = P["scenes"], P["items"], P["sfx"]
LOGO_TRACK = __import__("os").path.join(__import__("os").path.dirname(__file__), "paco3_vitrina_logo_track.json")


def shot(at, until, src, fg=True, depth=None, zoom=(1.0, 1.06), dim=0.0, enter=None, logo=False, photos=()):
    sc = {"at": round(at, 3), "until": round(until, 3), "kind": "shot", "src": src + ".mp4", "zoom": list(zoom), "dim": dim}
    if enter: sc["enter"] = enter
    if photos: sc["photos"] = [rel(ph, at) for ph in photos]
    if fg: sc["fg"] = src + "_fg.webm"
    if logo: sc["logo"] = {"src": "paco/marca/logo_vector_oscuro.svg", "track": json.load(open(LOGO_TRACK))}
    if depth:
        depth = dict(depth); depth["at"] = round(depth.get("at", at + 0.25) - at, 3); sc["depth"] = depth
    S.append(sc)


def plate(at, until, img, objects=(), zoom=(1.0, 1.05), dim=0.0, photos=()):
    S.append({"at": round(at, 3), "until": round(until, 3), "kind": "plate", "img": M3 + img + ".jpg", "zoom": list(zoom), "dim": dim,
              "photos": [rel(ph, at) for ph in photos],
              "objects": [dict(o, at=round(o["at"] - at, 3), **({"labelAt": round(o["labelAt"] - at, 3)} if "labelAt" in o else {})) for o in objects]})


def rel(ph, at):
    ph = dict(ph); ph["at"] = round(ph["at"] - at, 3)
    if "until" in ph: ph["until"] = round(ph["until"] - at, 3)
    return ph


def foto(img, x, y, w, at, rot=0, frm="abajo", **kw):  # foto de catálogo en marco crema (pieza completa)
    return {"img": M5 + img + ".jpg", "x": x, "y": y, "w": w, "at": at, "rot": rot, "kind": "marco", "from": frm, **kw}


def obj(img, x, y, w, at, **kw):
    return {"img": img, "x": x, "y": y, "w": w, "at": at, **kw}


def item(kind, at, until, **kw):
    I.append({"type": kind, "at": round(at, 3), "until": round(until, 3), **kw})


def sfx(t, s, vol=0.6):
    X.append({"t": round(t, 3), "src": s, "vol": vol})


F = lambda k: M5 + k
O = lambda k: M3 + "O_" + k + ".png"
LOGO = M3 + "G3_vitrina_logo"

if a.guion == "g1":
    P["episode"] = "EP. 1"
    K = ["negra", "mala", "calidad", "normal", "azufre", "ph", "sudor", "humedad", "perfume", "cremas", "rapido", ".925", "clienta", "brille"]
    l1, l2, l3, l4, l5, l6, l7, l8 = (L(k) for k in range(1, 9))
    t_cuando = A("Cuando", l7); t_sig = A("Síguenos", l8)
    shot(0, l1, F("F1_negra"), depth={"text": "NEGRA", "at": A("negra") - 0.15, "sub": "¿tu plata se puso…"}, zoom=(1.0, 1.1), enter="corte")
    item("sello", A("mala"), l1 - 0.05, text="¿MALA CALIDAD?", y=1420)
    plate(l1, l2, "P_muro_oscuro", photos=[foto("K_cliente_antes", 190, 520, 700, l1 + 0.1, rot=-2, caption="Pieza real oscurecida")], zoom=(1.0, 1.05))
    shot(l2, l3, F("F2_oxida"), depth={"text": "NORMAL", "at": A("normal", l2) - 0.1, "sub": "es"}, zoom=(1.0, 1.08))
    shot(l3, l4, F("F1_negra"), depth={"text": "AZUFRE", "at": A("azufre") - 0.1, "sub": "en el aire hay"}, zoom=(1.06, 1.0))
    item("particulas", A("azufre") + 0.2, l4 - 0.1)
    plate(l4, l5, "P_muro_claro", objects=[
        obj(O("tira_ph"), 250, 700, 330, A("pH", l4), rot=-8, label="pH de tu piel", dark=True),
        obj(O("sudor"), 820, 660, 300, A("sudor", l4), rot=6, label="sudor", dark=True),
        obj(O("gota"), 540, 930, 280, A("humedad", l4), label="humedad", dark=True),
        obj(O("perfume"), 270, 1180, 380, A("perfume", l4), rot=-6, label="perfume", dark=True),
        obj(O("crema"), 810, 1170, 360, A("cremas", l4), rot=5, label="cremas", dark=True)], zoom=(1.04, 1.0))
    plate(l5, l6, "P_muro_oscuro", objects=[
        obj(F("C_figaro_limpia.png"), 280, 960, 500, l5 + 0.2), obj(F("C_figaro_negra.png"), 800, 960, 500, l5 + 0.45)], zoom=(1.0, 1.06))
    item("comparar", l5 + 0.3, l6 - 0.1, la="Persona A", lb="Persona B", fastAt=A("rápido", l5))
    shot(l6, l7, F("F3_clara"), depth={"text": ".925", "at": A(".925", l6) - 0.1, "color": "#1d1a16", "sub": "también le pasa a la"}, zoom=(1.0, 1.08))
    plate(l7, t_cuando, "P_muro_oscuro", photos=[
        foto("K_an_sagrado_corazon", 80, 560, 450, l7 + 0.15, rot=-5, frm="izq"),
        foto("K_ar_halo", 550, 640, 450, l7 + 0.45, rot=4, frm="der")], zoom=(1.0, 1.06))
    item("nota", A("servir", l7) - 0.2, t_cuando - 0.1, text="Esto le sirve a tu negocio", y=1430)
    plate(t_cuando, l8, "P_muro_oscuro", photos=[foto("K_cliente_ad", 280, 470, 520, t_cuando + 0.1, rot=2, caption="Antes · Después")], zoom=(1.0, 1.04))
    item("nota", A("oscurezca", t_cuando) - 0.2, l8 - 0.1, kicker="PIEZA REAL", text="Oscurecerse no es mala calidad", y=1480)
    shot(l8, t_sig, F("F4_clara_b"), zoom=(1.08, 1.0), dim=0.35, fg=False)
    item("proximo", l8 + 0.2, t_sig - 0.05, kicker="PRÓXIMO VIDEO", text="Cómo hacer que tu plata brille más tiempo", y=1360)
    shot(t_sig, DUR, LOGO, fg=False, zoom=(1.0, 1.03), logo=True)
    item("cierre", t_sig, DUR, web="joyeriapaco.com", share="Compártelo con alguien que vende joyería")

elif a.guion == "g2":
    P["episode"] = "EP. 2"
    K = ["brillando", "perfume", "crema", "maquillaje", "alberca", "cloro", "seco", "humedad", "separado", "raspe", "clientas", "confianza", "925"]
    l1, l2, l3, l4, l5, l6, l7 = (L(k) for k in range(1, 8))
    t_mira = A("Mira"); t_nada = A("Nada", l5); t_se = A("Se", l6); t_sig = A("síguenos", l7)
    shot(0, t_mira, F("F3_clara"), depth={"text": "BRILLO", "at": A("brillando") - 0.15, "color": "#1d1a16", "sub": "¿quieres que siga con"}, zoom=(1.0, 1.1), enter="corte")
    shot(t_mira, l1, M5 + "G1_vitrina_figaro", fg=False, zoom=(1.0, 1.05))
    plate(l1, l2, "P_muro_claro", objects=[
        obj(O("perfume"), 290, 860, 400, A("perfume", l1), rot=-6, label="perfume", dark=True),
        obj(O("crema"), 800, 900, 380, A("crema", l1), rot=5, label="crema", dark=True)],
        photos=[foto("K_ar_gota_azul", 300, 500, 480, l1 + 0.1, rot=-3, frm="der", until=A("perfume", l1) - 0.2)], zoom=(1.0, 1.05))
    item("nota", A("maquillaje") + 0.1, l2 - 0.1, text="Primero perfume y crema, luego tus joyas", y=1430)
    shot(l2, l3, F("F2_oxida"), depth={"text": "CLORO", "at": A("cloro") - 0.1, "sub": "cuidado con el"}, zoom=(1.0, 1.08),
         photos=[foto("K_es_figaro_placa", 290, 520, 500, l2 + 0.1, rot=3, frm="izq", until=A("cloro") - 0.3)])
    plate(l3, l4, "P_muro_oscuro", objects=[obj(O("gota"), 780, 1060, 300, A("humedad", l3), rot=8, label="humedad")],
          photos=[foto("K_an_banda_diamantada", 110, 520, 520, l3 + 0.2, rot=-4, frm="izq")], zoom=(1.05, 1.0))
    item("flecha", A("seco", l3), l4 - 0.1, text="EN UN LUGAR SECO", dark=False, y=1500)
    plate(l4, l5, "P_muro_claro", photos=[
        foto("K_an_margarita", 60, 520, 330, A("cada", l4), rot=-6, frm="izq"),
        foto("K_ar_mono", 380, 600, 330, A("pieza", l4), rot=2, frm="abajo"),
        foto("K_dj_luna", 700, 520, 330, A("separado", l4), rot=6, frm="der")], zoom=(1.0, 1.05))
    item("flecha", A("rayan", l4), l5 - 0.1, text="SIN RAYONES NI ENREDOS", dark=True, y=1250)
    shot(l5, t_nada, F("F5_oscura"), depth={"text": "LIMPIEZA", "at": A("limpiar", l5) - 0.1, "sub": "con cuidado"}, zoom=(1.0, 1.08))
    plate(t_nada, l6, "P_muro_oscuro", photos=[foto("K_an_oval_agua", 230, 500, 620, t_nada, rot=-2)], zoom=(1.0, 1.05))
    item("flecha", t_nada + 0.05, l6 - 0.1, text="NADA QUE RASPE", dark=False, y=1450)
    shot(l6, t_se, F("F4_clara_b"), depth={"text": "CLIENTAS", "at": A("clientas", l6) - 0.1, "color": "#1d1a16", "sub": "compártelo con tus"}, zoom=(1.0, 1.07))
    plate(t_se, l7, "P_muro_oscuro", photos=[
        foto("K_ar_perla", 70, 500, 440, t_se + 0.1, rot=-5, frm="izq"),
        foto("K_an_corazon_rojo", 560, 580, 440, t_se + 0.4, rot=4, frm="der")], zoom=(1.0, 1.06))
    item("nota", A("confianza", t_se) - 0.2, l7 - 0.1, text="Más confianza en tu negocio", y=1430)
    shot(l7, t_sig, M5 + "G1_vitrina_figaro", zoom=(1.08, 1.0), dim=0.35, fg=False)
    item("proximo", l7 + 0.2, t_sig - 0.05, kicker="PRÓXIMO VIDEO", text="¿Qué significa el .925 de tu plata?", y=1360)
    shot(t_sig, DUR, LOGO, fg=False, zoom=(1.0, 1.03), logo=True)
    item("cierre", t_sig, DUR, web="joyeriapaco.com", share="Guárdalo y compártelo con tus clientas")

elif a.guion == "g3":
    P["episode"] = "EP. 3"
    K = [".925", "92.5", "7.5", "cobre", "pura", "blandita", "resistente", "anillos", "cadenas", "pulseras", "aretes", "reconocidas",
         "asesoria", "especialistas", "mayoreo"]
    l1, l2, l3, l4, l5, l6, l7, l8 = (L(k) for k in range(1, 9))
    t_te = A("Te"); t_perf = A("Perfecta", l4)
    shot(0, t_te, F("F3_clara"), depth={"text": ".925", "at": A(".925") - 0.15, "color": "#1d1a16", "sub": "¿qué significa el"}, zoom=(1.0, 1.1), enter="corte")
    shot(t_te, l1, M5 + "G1_vitrina_figaro", fg=False, zoom=(1.0, 1.05))
    plate(l1, l2, "P_muro_oscuro", objects=[obj(F("C_figaro_limpia.png"), 540, 760, 560, l1 + 0.1)], zoom=(1.0, 1.06))
    item("composicion", A("92.5 %", l1) - 0.3, l2 - 0.1, aAt=A("92.5 %", l1), bAt=A("7.5 %", l1), cuAt=A("cobre", l1), y=1180)
    shot(l2, l3, F("F4_clara_b"), depth={"text": "PURA", "at": A("pura", l2) - 0.1, "color": "#1d1a16", "sub": "¿por qué no plata"}, zoom=(1.0, 1.08))
    plate(l3, l4, "P_muro_claro", photos=[foto("K_ar_arracada_lisa", 230, 500, 620, l3 + 0.1, rot=-3)], zoom=(1.05, 1.0))
    item("dureza", A("blandita", l3) - 0.4, t_perf - 0.1, softAt=A("blandita", l3), resAt=A("resistente", l4), y=1150)
    shot(l4, t_perf, F("F3_clara"), depth={"text": "RESISTE", "at": A("resistente", l4) - 0.1, "color": "#1d1a16", "sub": "se vuelve más"}, zoom=(1.0, 1.08))
    plate(t_perf, l5, "P_muro_claro", photos=[
        foto("K_an_corazon_pave", 30, 470, 300, A("anillos", t_perf) - 0.1, rot=-6, frm="izq"),
        foto("K_es_figaro_placa", 280, 560, 300, A("cadenas", t_perf) - 0.1, rot=3, frm="abajo"),
        foto("K_es_figaro_lisa", 520, 470, 300, A("pulseras", t_perf) - 0.1, rot=-2, frm="abajo"),
        foto("K_ar_halo", 760, 560, 300, A("aretes", t_perf) - 0.1, rot=6, frm="der")], zoom=(1.0, 1.05))
    item("usos", t_perf, l5 - 0.1, y=1200, list=[{"label": "Anillos", "at": A("anillos", t_perf)}, {"label": "Cadenas", "at": A("cadenas", t_perf)},
         {"label": "Pulseras", "at": A("pulseras", t_perf)}, {"label": "Aretes", "at": A("aretes", t_perf)}])
    shot(l5, l6, M5 + "G1_vitrina_figaro", fg=False, zoom=(1.0, 1.06))
    item("sello925", A(".925", l5), l6 - 0.1, sub="Reconocida", sub2="en el mundo de la joyería", y=1360)
    shot(l6, l7, F("F3_clara"), depth={"text": "ASESORÍA", "at": A("asesoría", l6) - 0.1, "color": "#1d1a16", "sub": "dales una mejor"}, zoom=(1.08, 1.0))
    plate(l7, l8, "P_muro_oscuro", photos=[
        foto("K_an_san_miguel", 60, 520, 330, l7 + 0.1, rot=-6, frm="izq"),
        foto("K_ar_arracada_diamantada", 380, 600, 330, l7 + 0.35, rot=2, frm="abajo"),
        foto("K_dj_luna", 700, 520, 330, l7 + 0.6, rot=6, frm="der")], zoom=(1.0, 1.06))
    item("nota", A("especialistas", l7), l8 - 0.1, kicker="PACO 925", text="Especialistas en plata al mayoreo", y=1430)
    shot(l8, DUR, LOGO, fg=False, zoom=(1.0, 1.03), logo=True)
    item("cierre", l8, DUR, web="joyeriapaco.com", share="Síguenos para aprender más de la plata")

KS = {n2(k) for k in K}
P["keywords"] = sorted({n(w["w"]) for w in W if n2(w["w"]) in KS})

# ---- efectos (solo myinstants), más discretos que en v3 ----
sfx(0.0, "brillo_1", 0.45)
for s in S[1:]:
    sfx(s["at"] - 0.12, "whoosh_1", 0.35)
for s in S:
    for o in s.get("objects", []): sfx(s["at"] + o["at"], "pop_1", 0.35)
    for ph in s.get("photos", []): sfx(s["at"] + ph["at"], "whoosh_2", 0.25)
for it in I:
    t = it["type"]
    if t == "sello": sfx(it["at"], "pop_1", 0.45)
    if t in ("sello925", "proximo", "nota", "composicion", "dureza"): sfx(it["at"], "ding_1", 0.3)
    if t == "flecha": sfx(it["at"], "subida_1", 0.3)
    if t == "comparar": sfx(it["fastAt"], "pop_1", 0.4)
    if t == "usos":
        for u in it["list"]: sfx(u["at"], "pop_1", 0.3)
    if t == "tachado": sfx(it["strikeAt"], "whoosh_2", 0.4); sfx(it["goodAt"], "ding_1", 0.35)
    if t == "cierre": sfx(it["at"] + 0.4, "brillo_1", 0.45)
for z in S + I:
    assert z["until"] > z["at"], f"rango invertido: {z}"
for i_ in range(1, len(S)):
    assert abs(S[i_]["at"] - S[i_ - 1]["until"]) < 0.01, f"hueco entre escenas: {S[i_ - 1]['at']} {S[i_]['at']}"
json.dump(P, open(a.out, "w"), ensure_ascii=False, indent=1)
print(a.out, "dur", DUR, "escenas", len(S), "elementos", len(I), "sfx", len(X))
