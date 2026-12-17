"""Escenas v2 de Joyería Paco .925 (PacoPlata2.tsx) ancladas a palabras de la voz → sirven para ambas voces.

  python3 -I paco_specs2.py g1|g2|g3 voz.json paco2/voz/g1_fem.wav props.json [--offset 0.35]

Cada escena: toma 3D (video en public/paco2/tomas/<toma>.mp4), capítulo y elementos animados. Los efectos de sonido
(SOLO de la biblioteca myinstants, public/paco/sfx/) se listan en props["sfx"] y los mezcla paco_mezcla.py.
"""
import json, re, sys, unicodedata, argparse

ap = argparse.ArgumentParser()
ap.add_argument("guion"); ap.add_argument("voz"); ap.add_argument("wav"); ap.add_argument("out")
ap.add_argument("--offset", type=float, default=0.35, help="la voz entra tras el destello de apertura")
a = ap.parse_args()
d = json.load(open(a.voz))
OFF = a.offset
W = [dict(w, s=round(w["s"] + OFF, 3), e=round(w["e"] + OFF, 3)) for w in d["words"]]
DUR = round(d["duration"] + OFF + 1.2, 2)


def n(s):
    s = unicodedata.normalize("NFD", s.lower())
    return re.sub(r"[^a-z0-9.ñ]", "", "".join(c for c in s if unicodedata.category(c) != "Mn"))


def A(word, after=0.0, end=False):
    """inicio (o fin) de la primera palabra que coincide después de 'after' (segundos de video)."""
    for w in W:
        if w["s"] >= after - 0.01 and n(w["w"]) == n(word):
            return w["e"] if end else w["s"]
    raise SystemExit(f"ancla no encontrada: {word} después de {after}")


P = {"voz": a.wav, "offset": OFF, "duration": DUR, "words": W, "scenes": [], "items": [], "chapters": [], "sfx": [],
     "keywords": [], "glints": []}
S, I, C, X = P["scenes"], P["items"], P["chapters"], P["sfx"]


def scene(at, until, shot, zoom=(1.0, 1.08), split=None, dim=0.0, rate=None):
    S.append({"at": round(at, 3), "until": round(until, 3), "shot": shot, "zoom": list(zoom), "split": split, "dim": dim})


def item(kind, at, until, **kw):
    I.append({"type": kind, "at": round(at, 3), "until": round(until, 3), **kw})


def sfx(t, src, vol=0.6):
    X.append({"t": round(t, 3), "src": src, "vol": vol})


if a.guion == "g1":
    P["episode"] = "EP. 1"
    P["keywords"] = ["negra", "mala", "calidad", "calidad.", "azufre", "ph", "sudoracion", "humedad", "perfumes", "cosmeticos",
                     "acelerar", "oscurecerse", "persona", "otra.", ".925", "negocio", "clientes", "necesariamente", "brillo", "siguenos"]
    t_aqui, t_la = A("Aquí"), A("La")
    t_ademas = A("Además,"); t_poreso = A("Por", t_ademas)   # anclas en orden: "por" también aparece en "por qué"
    t_incluso = A("Incluso", t_poreso); t_si = A("Si", t_incluso)
    t_te = A("¿Te", A("necesariamente"))                      # "te" también aparece en "Aquí te explicamos"
    t_sig = A("Síguenos", t_te)
    # escenas 3D
    scene(0, t_aqui, "A_cadena_negra_acercar", zoom=(1.0, 1.12))
    scene(t_aqui, t_la, "B_cadena_limpia_orbita", zoom=(1.06, 1.0), dim=0.35)
    scene(t_la, t_ademas, "C_cadena_oxida_orbita", zoom=(1.0, 1.1))
    scene(t_ademas, t_poreso, "B_cadena_limpia_orbita", zoom=(1.12, 1.0), dim=0.55)
    scene(t_poreso, t_incluso, "split", split=["B_cadena_limpia_orbita", "A_cadena_negra_acercar"])
    scene(t_incluso, t_si, "D_anillo_macro", zoom=(1.0, 1.1))
    scene(t_si, A("explicarles"), "E_duo_subir", zoom=(1.0, 1.06), dim=0.5)
    scene(A("explicarles"), t_te, "C_cadena_oxida_orbita", zoom=(1.1, 1.0), dim=0.45)
    scene(t_te, DUR, "E_duo_subir", zoom=(1.08, 1.0), dim=0.3)
    # capítulos
    C += [
        {"at": t_la, "until": t_ademas - 0.1, "n": "1", "label": "¿POR QUÉ SE PONE NEGRA?"},
        {"at": t_ademas, "until": t_poreso - 0.1, "n": "2", "label": "LO QUE LA ACELERA"},
        {"at": t_poreso, "until": t_incluso - 0.1, "n": "3", "label": "CADA PIEL ES DISTINTA"},
        {"at": t_incluso, "until": t_si - 0.1, "n": "4", "label": "INCLUSO LA .925"},
        {"at": t_si, "until": t_te - 0.1, "n": "5", "label": "PARA TU NEGOCIO"},
    ]
    # gancho
    item("gancho", 0.0, t_aqui - 0.05, big="¿TU PLATA SE PUSO", accent="NEGRA?", stampAt=A("mala"), stamp="¿MALA CALIDAD?")
    item("encuesta", A("pensado"), t_aqui + 0.45, q="¿Te ha pasado?", a1="SÍ, A MÍ", a2="NUNCA", pickAt=A("calidad?") + 0.25)
    item("serie", t_aqui + 0.4, t_la - 0.05, title="¿Por qué se pone negra la plata?")  # sin encimarse con la encuesta
    # 1 azufre
    item("azufre", A("compuestos"), t_ademas - 0.1)
    item("formula", A("azufre") + 0.4, t_ademas - 0.1, text="Ag + S → Ag₂S", sub="sulfuro de plata: la capa oscura")
    item("experto", A("natural"), A("compuestos") - 0.1, text="Es un proceso NATURAL")
    # 2 factores
    item("factores", A("factores"), t_poreso - 0.1, list=[
        {"icon": "ph", "label": "pH de la piel", "at": A("pH", t_ademas)},
        {"icon": "sudor", "label": "Sudoración", "at": A("sudoración,")},
        {"icon": "humedad", "label": "Humedad", "at": A("humedad,")},
        {"icon": "perfume", "label": "Perfumes", "at": A("perfumes")},
        {"icon": "cosmetico", "label": "Cosméticos", "at": A("cosméticos")}],
        speedAt=A("acelerar", t_ademas))
    # 3 cada persona
    item("comparar", t_poreso + 0.3, t_incluso - 0.1, la="PERSONA A", lb="PERSONA B", fastAt=A("rápido", t_poreso))
    # 4 .925
    item("sello925", A(".925", t_incluso) - 0.1, t_si - 0.1, sub="92.5 % plata pura", colorAt=A("cambio", t_incluso))
    # 5 negocio
    item("chat", A("dudas", t_si), A("necesariamente") - 0.2,
         q="¿Por qué se puso negra? ¿Es de mala calidad? 😟", r="Es un proceso natural de la plata ✨", rAt=A("explicarles", t_si))
    item("tachado", A("necesariamente"), t_te - 0.1, bad="MALA CALIDAD", good="PROCESO NATURAL", goodAt=A("calidad.", A("necesariamente")) )
    item("experto", t_si + 0.2, A("dudas", t_si) - 0.1, text="Dato de experto para tu negocio")
    # cierre
    item("proximo", t_te, t_sig - 0.05, kicker="PRÓXIMO VIDEO", text="Cómo conservar el brillo de tu plata")
    item("cierre", t_sig, DUR, web="joyeriapaco.com", share="Compártelo con alguien que vende joyería")
    # destellos sobre la pieza
    P["glints"] = [A("plata"), A("natural"), A(".925", t_incluso) + 0.3, A("brillo", t_te), t_sig + 0.4]

elif a.guion == "g2":
    P["episode"] = "EP. 2"
    P["keywords"] = ["brillo", "cinco", "consejos", "perfumes,", "cremas", "cosmeticos.", "piscina,", "cloro", "seco", "humedad.",
                     "separado", "rayones,", "limpieza", "abrasivas.", "clientes", "clientes.", "confianza", "negocio.", "guarda", "comparte"]
    t_estos = A("Estos")
    t_n = [A("Número")]
    for _ in range(3): t_n.append(A("Número", t_n[-1] + 0.5))
    t_n.append(A("número", t_n[-1] + 0.5))           # "Y número cinco"
    t_si = A("Si", t_n[4]); t_gu = A("Guarda", t_si); t_sig = A("Sigue", t_gu)
    t_gen = A("generar", t_si)
    scene(0, t_estos, "F_cadena_limpia_acercar", zoom=(1.0, 1.12))
    scene(t_estos, t_n[0], "E_duo_subir", zoom=(1.08, 1.0), dim=0.45)
    scene(t_n[0], t_n[1], "G_anillo_limpio_orbita", zoom=(1.0, 1.08))
    scene(t_n[1], t_n[2], "B_cadena_limpia_orbita", zoom=(1.1, 1.0))
    scene(t_n[2], t_n[3], "H_anillo_limpio_macro", zoom=(1.0, 1.1))
    scene(t_n[3], t_n[4], "E_duo_subir", zoom=(1.0, 1.08))
    scene(t_n[4], t_si, "G_anillo_limpio_orbita", zoom=(1.1, 1.0))
    scene(t_si, A("es", A("clientes", t_si)), "F_cadena_limpia_acercar", zoom=(1.0, 1.08), dim=0.4)
    scene(A("es", A("clientes", t_si)), t_gu, "H_anillo_limpio_macro", zoom=(1.08, 1.0), dim=0.35)
    scene(t_gu, t_sig, "B_cadena_limpia_orbita", zoom=(1.0, 1.08), dim=0.4)
    scene(t_sig, DUR, "E_duo_subir", zoom=(1.08, 1.0), dim=0.3)
    labels = ["PERFUME PRIMERO", "FUERA DE LA PISCINA", "LUGAR SECO", "CADA PIEZA APARTE", "LIMPIEZA ADECUADA"]
    ends = t_n[1:] + [t_si]
    for k in range(5):
        C.append({"at": t_n[k], "until": ends[k] - 0.1, "n": str(k + 1), "label": labels[k]})
    C.append({"at": t_si, "until": t_gu - 0.1, "n": "★", "label": "PARA TU NEGOCIO"})
    item("gancho", 0.0, t_estos - 0.05, big="¿QUIERES CONSERVAR EL", accent="BRILLO?", stampAt=t_estos - 0.6, stamp="5 CONSEJOS", stampColor="#f3d97a")
    item("encuesta", A("conserve"), t_estos + 0.45, q="¿Se te opaca la plata?", a1="SÍ, SEGUIDO", a2="CASI NUNCA", pickAt=A("tiempo?") + 0.25)
    item("serie", t_estos + 0.4, t_n[0] - 0.05, title="5 consejos para conservar el brillo de tu plata")
    cons = [("perfume", "Primero perfume y crema, después la joya", "check", A("después")),
            ("piscina", "Quítatela antes de entrar a la piscina", "x", A("cloro")),
            ("seco", "Guárdala en un lugar seco", "check", A("seco")),
            ("estuche", "Cada pieza por separado", "check", A("separado")),
            ("limpieza", "Limpieza adecuada, nada abrasivo", "check", A("adecuados"))]
    for k, (ic, ti, mk, mt) in enumerate(cons):
        item("consejo", t_n[k] + 0.25, ends[k] - 0.1, n=k + 1, total=5, icon=ic, title=ti, mark=mk, markAt=mt)
    item("chat", A("compartir", t_si), t_gen - 0.15, q="¿Cómo la cuido para que no pierda su brillo? 🤔", r="¡Te comparto 5 consejos! ✨",
         rAt=A("recomendaciones", t_si))
    item("experto", t_gen, t_gu - 0.1, text="Genera confianza en tu negocio")
    item("proximo", t_gu, t_sig - 0.05, kicker="PRÓXIMO VIDEO", text="¿Qué significa el .925 de tu plata?")
    item("cierre", t_sig, DUR, web="joyeriapaco.com", share="Guárdalo y compártelo con tus clientes")
    P["glints"] = [A("brillo"), A("seco"), A("adecuados"), A("confianza"), t_sig + 0.4]

elif a.guion == "g3":
    P["episode"] = "EP. 3"
    P["keywords"] = [".925", "92.5", "7.5", "pura", "cobre.", "100", "blando,", "deformarse.", "resistencia", "durabilidad,", "anillos,",
                     "cadenas,", "pulseras,", "aretes", "estandares", "reconocidos", "valor", "asesoria", "especialistas", "mayoreo.", "siguenos"]
    t_en = A("en"); t_este = A("Este"); t_pero = A("Pero,"); t_porque = A("Porque"); t_al = A("Al", t_porque)
    t_ideal = A("ideal"); t_poreso = A("Por", t_ideal); t_con = A("Conocer"); t_enJ = A("En", t_con); t_desc = A("Descubre")
    t_9252 = A(".925", t_poreso)
    scene(0, t_en + 0.3, "H_anillo_limpio_macro", zoom=(1.0, 1.12))
    scene(t_en + 0.3, A("compuesta") - 0.2, "E_duo_subir", zoom=(1.08, 1.0), dim=0.5)
    scene(A("compuesta") - 0.2, A("y", A("pura")), "G_anillo_limpio_orbita", zoom=(1.0, 1.08))
    scene(A("y", A("pura")), t_pero, "B_cadena_limpia_orbita", zoom=(1.1, 1.0))
    scene(t_pero, A("metal"), "F_cadena_limpia_acercar", zoom=(1.0, 1.1))
    scene(A("metal"), t_al, "G_anillo_limpio_orbita", zoom=(1.1, 1.0))
    scene(t_al, t_ideal, "E_duo_subir", zoom=(1.0, 1.08))
    scene(t_ideal, t_poreso, "B_cadena_limpia_orbita", zoom=(1.08, 1.0), dim=0.35)
    scene(t_poreso, t_con, "H_anillo_limpio_macro", zoom=(1.0, 1.1))
    scene(t_con, A("brindar"), "F_cadena_limpia_acercar", zoom=(1.08, 1.0), dim=0.4)
    scene(A("brindar"), t_enJ, "G_anillo_limpio_orbita", zoom=(1.0, 1.08), dim=0.4)
    scene(t_enJ, t_desc, "E_duo_subir", zoom=(1.08, 1.0), dim=0.3)
    scene(t_desc, DUR, "B_cadena_limpia_orbita", zoom=(1.0, 1.06), dim=0.3)
    C += [
        {"at": t_este, "until": t_pero - 0.1, "n": "1", "label": "¿QUÉ SIGNIFICA?"},
        {"at": t_pero, "until": t_al - 0.1, "n": "2", "label": "¿POR QUÉ NO 100 % PURA?"},
        {"at": t_al, "until": t_poreso - 0.1, "n": "3", "label": "MÁS RESISTENCIA"},
        {"at": t_poreso, "until": t_con - 0.1, "n": "4", "label": "UN ESTÁNDAR MUNDIAL"},
        {"at": t_con, "until": t_enJ - 0.1, "n": "5", "label": "PARA TU NEGOCIO"},
    ]
    item("gancho", 0.0, t_en + 0.25, big="¿QUÉ SIGNIFICA EL", accent=".925?", stampAt=A("aparece"), stamp="EN TU JOYERÍA", stampColor="#f3d97a")
    item("encuesta", A("preguntado"), t_en + 0.7, q="¿Sabías qué significa?", a1="SÍ, LO SÉ", a2="NI IDEA", pickAt=A(".925") + 0.7)
    item("serie", t_en + 0.65, A("compuesta") - 0.25, title="¿Qué significa el .925?")
    item("composicion", A("compuesta") - 0.15, t_pero - 0.1, aAt=A("92.5"), bAt=A("7.5"), cuAt=A("cobre."))
    item("dureza", t_pero + 0.2, t_ideal - 0.1, softAt=A("blando,"), resAt=A("resistencia"))
    item("usos", t_ideal, t_poreso - 0.1, list=[{"label": "Anillos", "at": A("anillos,")}, {"label": "Cadenas", "at": A("cadenas,")},
         {"label": "Pulseras", "at": A("pulseras,")}, {"label": "Aretes", "at": A("aretes")}, {"label": "Accesorios", "at": A("accesorios.")}])
    item("sello925", t_9252 - 0.1, t_con - 0.1, sub="Estándar reconocido", sub2="en el mundo de la joyería")
    item("chat", t_con + 0.3, t_enJ - 0.15, q="¿Por qué conviene la plata .925? 🤔", r="Es más resistente y duradera ✨", rAt=A("asesoría"))
    item("experto", t_enJ, t_desc - 0.1, text="Especialistas en plata al mayoreo")
    item("cierre", t_desc, DUR, web="joyeriapaco.com", share="Síguenos para aprender más de la plata")
    P["glints"] = [A(".925") + 0.2, A("pura"), A("resistencia"), t_9252 + 0.3, t_desc + 0.4]

# ---- efectos (myinstants) ----
sfx(0.0, "brillo_1", 0.5)
for s in S[1:]:
    sfx(s["at"] - 0.12, "whoosh_1", 0.45)
for c in C:
    sfx(c["at"] + 0.05, "click_1", 0.35)
for it in I:
    t = it["type"]
    if t == "gancho": sfx(it["stampAt"], "pop_1", 0.6)
    if t == "encuesta": sfx(it["at"] + 0.2, "pop_1", 0.4); sfx(it["pickAt"], "click_1", 0.5)
    if t == "factores":
        for x in it["list"]: sfx(x["at"], "pop_1", 0.45)
        sfx(it["speedAt"], "subida_1", 0.4)
    if t in ("formula", "sello925", "proximo"): sfx(it["at"], "ding_1", 0.4)
    if t == "chat": sfx(it["at"] + 0.1, "pop_1", 0.45); sfx(it["rAt"], "pop_1", 0.45)
    if t == "tachado": sfx(it["at"] + 0.3, "whoosh_2", 0.4); sfx(it["goodAt"], "ding_1", 0.45)
    if t == "consejo": sfx(it["at"], "ding_1", 0.4); sfx(it["markAt"], "pop_1", 0.5)
    if t == "composicion": sfx(it["aAt"], "subida_1", 0.35); sfx(it["bAt"], "pop_1", 0.45); sfx(it["cuAt"], "pop_1", 0.4)
    if t == "dureza": sfx(it["softAt"], "pop_1", 0.45); sfx(it["resAt"], "subida_1", 0.4)
    if t == "usos":
        for x in it["list"]: sfx(x["at"], "pop_1", 0.45)
    if t == "cierre": sfx(it["at"] + 0.1, "whoosh_4", 0.45); sfx(it["at"] + 0.6, "brillo_1", 0.5)
for g in P["glints"]:
    sfx(g, "brillo_1", 0.3)
for z in S + I + C:
    assert z["until"] > z["at"], f"rango invertido: {z}"
for s_ in S:
    if s_["until"] - s_["at"] > 8.0: print("aviso: escena > 8 s, la toma se queda quieta al final:", s_["shot"], s_["at"])
for i_ in range(1, len(S)):
    assert abs(S[i_]["at"] - S[i_ - 1]["until"]) < 0.01, f"hueco entre escenas: {S[i_ - 1]} {S[i_]}"
json.dump(P, open(a.out, "w"), ensure_ascii=False, indent=1)
print(a.out, "dur", DUR, "escenas", len(S), "elementos", len(I), "sfx", len(X))
