"""Música de fondo ORIGINAL para Joyería Paco .925 (compuesta aquí, sin derechos de terceros).
Genera un MIDI (mido) y lo interpreta con FluidSynth + FluidR3_GM (licencia MIT; apt: fluidsynth fluid-soundfont-gm).

Estilo: elegante y moderno, 92 BPM, Re mayor con acordes de 7ª/9ª (I–vi–IV–V), piano eléctrico, colchón cálido,
bajo suave, batería ligera con swing y un motivo de celesta de 3 notas ("brillo de plata") = firma sonora de la marca
al inicio y al final.

  python3 -I paco_musica.py salida.wav --dur 58 [--bpm 92] [--seed 7] [--corte 50.5]
  --corte: segundo en que entra el cierre (se vacía la batería y suena el motivo final).
"""
import argparse, os, random, subprocess, tempfile
import mido

ap = argparse.ArgumentParser()
ap.add_argument("out"); ap.add_argument("--dur", type=float, required=True)
ap.add_argument("--bpm", type=float, default=92); ap.add_argument("--seed", type=int, default=7)
ap.add_argument("--corte", type=float, default=None)
a = ap.parse_args()
random.seed(a.seed)
TPB = 480
beat = 60 / a.bpm
nbeats = int(a.dur / beat) + 8
corte_b = int((a.corte if a.corte else a.dur - 6) / beat)

# canales: 0 piano eléctrico, 1 colchón, 2 bajo, 3 celesta, 4 cuerdas, 9 batería
PROG = {0: 4, 1: 89, 2: 33, 3: 8, 4: 49}
D, B, G, A = 62, 59, 55, 57
CHORDS = [  # (bajo, voces) — Dmaj9, Bm9, Gmaj7(9), A6sus→A
    (38, [D, 66, 69, 73, 76]),
    (35, [B, 62, 66, 69, 73]),
    (31, [G, 62, 66, 69, 71]),
    (33, [A, 62, 64, 66, 69]),
]
ev = []  # (tick, msg)


def note(ch, n, t_beats, dur_beats, vel):
    t = int(t_beats * TPB); d = max(1, int(dur_beats * TPB))
    vel = max(1, min(127, int(vel + random.uniform(-6, 6))))
    ev.append((t, mido.Message("note_on", channel=ch, note=n, velocity=vel)))
    ev.append((t + d, mido.Message("note_off", channel=ch, note=n, velocity=0)))


def sw(x):  # swing en corcheas
    return x + (0.08 if abs((x * 2) % 2 - 1) < 1e-6 else 0)


bars = nbeats // 4
for bar in range(bars):
    b0 = bar * 4
    bass, voc = CHORDS[bar % 4]
    intro = bar < 2
    outro = b0 >= corte_b
    # colchón: acorde largo, entra suave
    for n in voc[:4]:
        note(1, n, b0, 4, 34 if intro else 46)
    # piano eléctrico: arpegio sincopado
    pat = [0, 0.5, 1.5, 2, 2.5, 3.5] if not outro else [0, 2]
    for k, p in enumerate(pat):
        n = voc[(k * 2 + bar) % len(voc)] + (12 if k % 3 == 2 else 0)
        note(0, n, sw(b0 + p), 0.9, 62 if not intro else 54)
    if intro:
        continue
    # bajo
    if not outro:
        note(2, bass, b0, 1.4, 78); note(2, bass + 12 if bar % 2 else bass + 7, sw(b0 + 1.5), 0.5, 64)
        note(2, bass, b0 + 2, 1.2, 72); note(2, bass + 7, sw(b0 + 3.5), 0.45, 60)
    else:
        note(2, bass, b0, 4, 62)
    # cuerdas: nota larga arriba cada 2 compases (sección media)
    if bar % 2 == 0 and 4 <= bar and not outro:
        note(4, voc[-1] + 12, b0, 8, 38)
    # batería ligera con swing
    if not outro:
        for h in range(8):
            note(9, 42, sw(b0 + h * 0.5), 0.25, 46 if h % 2 else 58)   # hat cerrado
        note(9, 36, b0, 0.5, 84); note(9, 36, sw(b0 + 2.5), 0.5, 64)  # bombo
        note(9, 37, b0 + 1, 0.5, 58); note(9, 37, b0 + 3, 0.5, 64)    # aro
        if bar % 4 == 3:
            note(9, 70, b0 + 3.5, 0.25, 50); note(9, 70, b0 + 3.75, 0.25, 44)  # shaker de remate


def motivo(t):  # "brillo de plata": La–Re–Fa# arriba
    for k, n in enumerate([81, 86, 90]):
        note(3, n, t + k * 0.5, 2.5, 80 - k * 6)


motivo(0.5)
motivo(corte_b + 0.5)
end_b = int(a.dur / beat)
for n in CHORDS[0][1]:  # acorde final de Re
    note(1, n, corte_b + 4, max(2, end_b - corte_b - 4), 40)

mid = mido.MidiFile(ticks_per_beat=TPB)
tr = mido.MidiTrack(); mid.tracks.append(tr)
tr.append(mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(a.bpm)))
for ch, pg in PROG.items():
    tr.append(mido.Message("program_change", channel=ch, program=pg))
    tr.append(mido.Message("control_change", channel=ch, control=91, value=70 if ch != 9 else 30))  # reverb
tr.append(mido.Message("control_change", channel=2, control=7, value=96))
tr.append(mido.Message("control_change", channel=1, control=7, value=88))
tr.append(mido.Message("control_change", channel=4, control=7, value=72))
last = 0
for t, m in sorted(ev, key=lambda x: (x[0], x[1].type == "note_on")):
    m.time = t - last; last = t; tr.append(m)

tmp = tempfile.mkdtemp()
mp, raw = os.path.join(tmp, "m.mid"), os.path.join(tmp, "raw.wav")
mid.save(mp)
subprocess.run(["fluidsynth", "-ni", "-q", "-g", "0.7", "-r", "48000", "-F", raw, "/usr/share/sounds/sf2/FluidR3_GM.sf2", mp], check=True)
# pulido: limpia graves, compresión suave, fundido de salida, −20 LUFS (cama bajo la voz)
af = (f"highpass=f=35,acompressor=threshold=0.25:ratio=2:attack=20:release=250,"
      f"afade=t=out:st={a.dur - 2.5}:d=2.5,loudnorm=I=-20:TP=-2:LRA=11")
subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", raw, "-t", str(a.dur), "-af", af, "-ar", "48000", "-ac", "2", a.out], check=True)
print("ok", a.out)
