"""Videos de Yahir v5 (álbum de dic 2026): Top 5 regalos, Visítanos en Malinalco, Decants y 3 cosas que me dejó emprender.
Fotos de producto (fotogramas de sus propias tomas), fotos de reacción reales (Pexels, licencia libre), tarjetas y efectos
anclados a palabras. Los cuatro van EN BUCLE (pedido del usuario): nada después de la última palabra.
Uso: python3 v5_post.py [video] words.json sfx_extra.json      -> efectos a mano
     python3 v5_post.py <video> words.json --props props.json  -> props.stickers y props.ctas
"""
import difflib, json, re, sys, unicodedata

import os
if sys.argv[1].endswith(".json"): sys.argv.insert(1, os.path.basename(sys.argv[1]).split(".")[0])  # cortes/<video>.words.json
V = sys.argv[1]; W = json.load(open(sys.argv[2]))
def b(s):
    s = unicodedata.normalize("NFD", s.lower()); s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9ñ]", "", s)
def t(formas, after=0.0, end=False):
    formas = {b(f) for f in formas}
    for w in W:
        if w[0] >= after - 1e-6 and b(w[2]) in formas: return w[1] if end else w[0]
    for w in W:  # Whisper deforma palabras ("Undican", "regreses"): segunda pasada parecida
        x = b(w[2])
        if w[0] >= after - 1e-6 and len(x) > 2 and any(len(f) > 3 and (f in x or difflib.SequenceMatcher(None, f, x).ratio() >= 0.75) for f in formas):
            print(f"{V}: ancla aproximada {w[2]!r} para {sorted(formas)}", file=sys.stderr); return w[1] if end else w[0]
    raise SystemExit(f"{V}: no encuentro {formas} después de {after}")
ORO, CORAL, MENTA = "#FFC83D", "#FF6B5B", "#5BE3B0"
G = "yahir/img/"; F = "yahir/v5/"
FIN = W[-1][1]
ST, CT, X = [], [], []
def foto(a, z, src, x, y=0.76, w=340, rot=0, borde=None):
    d = {"t0": a, "t1": z, "src": src, "x": x, "y": y, "w": w, "rot": rot}
    if borde: d["borde"] = borde
    ST.append(d)
def card(a, z, icono, titulo, sub=None, color=ORO, y=0.78, w=600, desde=None):
    d = {"t0": a, "t1": z, "x": 0.5, "y": y, "w": w, "icono": icono, "titulo": titulo, "color": color}
    if sub: d["sub"] = sub
    if desde: d["desde"] = desde
    CT.append(d)
def fx(tt, arch, db=-14): X.append({"t": max(0.0, tt), "archivo": arch, "db": db, "alinear": "inicio"})

if V == "top5":
    regalos = t({"regalos", "regalas"}); aqui = t({"aqui"}, after=regalos, end=True)
    n5 = t({"5", "cinco"}, after=aqui); pesos5 = t({"pesos"}, after=n5, end=True); c400 = t({"400"}, after=n5)
    tenis = t({"tenis"}, after=pesos5); entrenar = t({"trenar", "entrenar"}, after=tenis, end=True)
    n3 = t({"3", "tres"}, after=entrenar); dec = t({"dican", "dica", "decant", "dicas"}, after=n3)
    p90 = t({"90", "noventa"}, after=dec); pesos3 = t({"pesos"}, after=p90, end=True)
    n2 = t({"2", "dos"}, after=pesos3); combo = t({"combo"}, after=n2); mil = t({"mil", "1000"}, after=combo); pesos2 = t({"pesos"}, after=mil, end=True)
    n1 = t({"1", "uno"}, after=pesos2); gorra = t({"gorra"}, after=n1); usa = t({"usa"}, after=gorra, end=True)
    calid = t({"canidades", "calidades"}, after=usa, end=True)
    aparto = t({"aparto"}, after=calid); mexico = t({"mexico"}, after=aparto, end=True)
    foto(regalos - 0.1, aqui + 0.2, F + "regalo_feliz.jpg", 0.5, 0.80, 460, -3)
    foto(n5 - 0.05, pesos5 + 0.25, F + "playera.jpg", 0.80, 0.74, 330, 4, ORO)
    card(tenis - 0.1, entrenar + 0.25, "estrella", "Número 4", "Tenis para entrenar", CORAL, w=520)
    foto(tenis - 0.05, entrenar + 0.25, F + "tenis.jpg", 0.22, 0.62, 300, -4, CORAL)
    foto(dec - 0.05, pesos3 + 0.25, F + "decants.jpg", 0.78, 0.76, 340, 4, MENTA)
    foto(dec + 0.4, pesos3 + 0.25, F + "decant_mano.jpg", 0.22, 0.74, 300, -4)
    foto(combo - 0.05, pesos2 + 0.25, G + "nuestra1.jpg", 0.22, 0.75, 300, -5, ORO)
    foto(combo + 0.25, pesos2 + 0.25, F + "playera.jpg", 0.78, 0.75, 300, 5, ORO)
    foto(gorra - 0.05, usa + 0.3, G + "nuestra2.jpg", 0.22, 0.75, 300, -5, ORO)
    foto(gorra + 0.2, usa + 0.3, G + "nuestra3.jpg", 0.78, 0.75, 300, 5, ORO)
    foto(usa + 0.3, calid + 0.25, F + "abuela_cool.jpg", 0.5, 0.80, 420, 3)
    card(aparto - 0.1, mexico + 0.3, "chat", "Apártalo por WhatsApp", "Envíos a todo México", MENTA)
    fx(0.02, "whoosh_4", -16); fx(regalos - 0.1, "pop_1", -13)
    for x in (n5, tenis, n3, n2, n1): fx(x - 0.05, "whoosh_1", -17); fx(x + 0.1, "pop_2", -12)
    for x in (c400, p90, mil): fx(x - 0.05, "kaching_1", -15)
    fx(usa + 0.3, "boing_1", -15); fx(aparto - 0.1, "ding_1", -15)

elif V == "malinalco":
    malin = t({"malinalco", "malinalco"}); aqui = t({"aqui"}, after=malin, end=True)
    estamos = t({"estamos"}, after=aqui); centro = t({"centro"}, after=estamos, end=True)
    gorras = t({"gorras"}, after=centro); calid = t({"canidades", "calidades"}, after=gorras, end=True)
    play = t({"playeras"}, after=calid); tenis = t({"tenis"}, after=play); dec = t({"dicas", "decants", "decant"}, after=tenis)
    perf = t({"perfumes", "perfume"}, after=dec, end=True)
    asesoro = t({"asesoro"}, after=perf); va = t({"va"}, after=asesoro, end=True)
    abrimos = t({"abrimos"}, after=va); tarde = t({"tarde"}, after=t({"media"}, after=abrimos), end=True)
    regre = t({"regalice", "regresaste", "regreses", "regresas"}, after=tarde); mando = t({"mando", "manda", "domando", "lomando"}, after=regre); mexico = t({"mexico", "menco"}, after=mando, end=True)
    vienes = t({"vienes"}, after=mexico)
    card(malin - 0.1, aqui + 0.3, "pin", "Yahir Shop", "Malinalco", ORO, w=480)
    card(estamos - 0.1, centro + 0.4, "pin", "Av. del Panteón y Calle Morelos", "A 5 minutos del centro", CORAL, w=700)
    foto(gorras - 0.05, calid + 0.2, G + "nuestra4.jpg", 0.22, 0.75, 300, -5, ORO)
    foto(gorras + 0.3, calid + 0.2, G + "nuestra5.jpg", 0.78, 0.75, 300, 5, ORO)
    foto(play - 0.05, perf + 0.3, F + "playera.jpg", 0.20, 0.73, 280, -5)
    foto(tenis - 0.05, perf + 0.3, F + "tenis.jpg", 0.50, 0.82, 300, 2)
    foto(dec - 0.05, perf + 0.3, F + "decants.jpg", 0.80, 0.73, 280, 5)
    card(asesoro - 0.1, va + 0.3, "check", "Te asesoro", "Prueba todo con calma", MENTA, w=520)
    card(abrimos - 0.1, tarde + 0.4, "fecha", "Abrimos todos los días", "12:00 a 7:30 de la tarde", ORO, w=620)
    foto(regre - 0.1, mando - 0.05, F + "ventana.jpg", 0.5, 0.78, 460, -3)
    card(mando - 0.05, mexico + 0.35, "envio", "Envíos a todo México", None, MENTA, w=560)
    card(vienes - 0.1, FIN, "pin", "Yahir Shop", "Malinalco", ORO, w=480)
    fx(0.02, "whoosh_4", -16); fx(malin - 0.1, "pop_1", -13); fx(estamos - 0.1, "whoosh_3", -17)
    for x in (gorras, play, tenis, dec): fx(x - 0.05, "pop_2", -12)
    fx(asesoro - 0.1, "ding_1", -15); fx(abrimos - 0.1, "whoosh_1", -17); fx(regre - 0.1, "triste_1", -16)
    fx(mando - 0.05, "whoosh_1", -17); fx(vienes - 0.1, "pop_1", -13)

elif V == "decants":
    perf = t({"prefume", "perfume"}); gusto = t({"gusto"}, after=perf, end=True)
    dec = t({"regalondica", "decant", "dica"}, after=gusto); chiq = t({"chiquito"}, after=dec, end=True)
    dias = t({"dias"}, after=chiq); gusta = t({"gusta"}, after=dias, end=True)
    dos = t({"dos", "2"}, after=gusta); dif = t({"diferentes"}, after=dos, end=True)
    p90 = t({"90", "noventa"}, after=dif); estilo = t({"estilo"}, after=p90, end=True)
    ultimo = t({"ultimo"}, after=estilo); el = t({"el"}, after=t({"pasas"}, after=ultimo), end=True)
    gastarte = t({"gastarte"}, after=el)
    foto(perf - 0.1, gusto + 0.35, F + "asco.jpg", 0.5, 0.80, 440, -3)
    foto(dec - 0.05, chiq + 0.3, F + "decants.jpg", 0.78, 0.75, 340, 4, MENTA)
    foto(dec + 0.4, chiq + 0.3, F + "decant_mano.jpg", 0.22, 0.75, 300, -4)
    foto(dias - 0.1, gusta + 0.3, F + "probando_perfume.jpg", 0.5, 0.80, 440, 3)
    card(dos - 0.1, dif + 0.3, "estrella", "2 o 3 aromas", "por lo que cuesta una botella", ORO, w=600)
    card(p90 - 0.1, estilo + 0.3, "check", "Desde $90", "Te ayudo a escoger", MENTA, w=520)
    card(ultimo - 0.1, el + 0.3, "chat", "Apártalo por WhatsApp", "y pasas por él", CORAL, w=600)
    fx(0.02, "whoosh_4", -16); fx(gusto - 0.25, "boing_1", -15); fx(dec - 0.05, "pop_2", -12)
    fx(dias - 0.1, "whoosh_1", -17); fx(dos - 0.1, "pop_1", -13); fx(p90 - 0.05, "kaching_1", -15)
    fx(ultimo - 0.1, "ding_1", -15); fx(gastarte - 0.05, "whoosh_3", -17)

elif V == "emprender":
    cosas = t({"cosas"}); uno = t({"uno"}, after=cosas); todos = t({"todos"}, after=uno, end=True)
    llega = t({"llega"}, after=todos, end=True)
    dos = t({"todos", "dos"}, after=llega); conf = t({"confianza"}, after=dos); hace = t({"hace", "haces", "das"}, after=conf, end=True)
    tres = t({"tres"}, after=hace); numeros = t({"numeros"}, after=tres, end=True)
    a2027 = t({"2027"}, after=numeros); proceso = t({"proceso"}, after=a2027, end=True)
    gracias = t({"gracias"}, after=proceso); verdad = t({"verdad"}, after=gracias, end=True)
    emprendes = t({"imprendes", "emprendes"}, after=verdad)
    card(uno - 0.1, llega + 0.25, "estrella", "1. Tu producto tiene a su gente", None, ORO, y=0.84, w=720)
    foto(uno + 0.3, todos + 0.35, F + "ignorando.jpg", 0.5, 0.66, 420, -3)
    card(dos - 0.1, hace + 0.25, "check", "2. Confianza y buen trato", "más que lo barato", MENTA, y=0.84, w=640)
    card(tres - 0.1, numeros + 0.3, "estrella", "3. Conoce tus números", None, CORAL, y=0.84, w=600)
    foto(t({"dinero"}, after=tres) - 0.1, numeros + 0.3, F + "cuentas.jpg", 0.5, 0.66, 420, 3)
    foto(a2027 - 0.1, proceso + 0.3, F + "confeti.jpg", 0.5, 0.78, 480, -2)
    card(gracias - 0.1, verdad + 0.35, "corona", "Gracias por confiar", "Yahir Shop", ORO, w=520)
    fx(0.02, "whoosh_4", -16)
    for x in (uno, dos, tres): fx(x - 0.05, "pop_2", -12)
    fx(todos - 0.2, "boing_1", -15); fx(conf - 0.05, "ding_1", -15); fx(numeros - 0.4, "kaching_1", -15)
    fx(a2027 - 0.05, "tada_1", -13); fx(gracias - 0.05, "brillo_1", -15); fx(emprendes - 0.05, "whoosh_1", -17)
else:
    raise SystemExit("video desconocido")

if "--props" in sys.argv:
    pp = sys.argv[sys.argv.index("--props") + 1]; P = json.load(open(pp))
    P["stickers"] = ST; P["ctas"] = CT
    json.dump(P, open(pp, "w"), ensure_ascii=False); print(V, len(ST), "fotos +", len(CT), "tarjetas")
else:
    json.dump(X, open(sys.argv[3], "w"), indent=1); print(V, len(X), "efectos a mano")
