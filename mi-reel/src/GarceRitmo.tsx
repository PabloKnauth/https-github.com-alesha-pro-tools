// Montaje a ritmo de música para Grupo Garce (inmobiliaria): tomas pre-cortadas exactas al cuadro (sfx/../tomas.py)
// + transiciones dinámicas en cada corte: barrido con desenfoque direccional, zoom con desenfoque, golpe de zoom,
// separación RGB con sacudida en golpes fuertes, destellos, luz cálida ("light leak"), estroboscopio y tríptico.
// Títulos de dos niveles (Poppins fina / gruesa + Playfair itálica), como los subtítulos de la marca.
import React from "react";
import {
  AbsoluteFill, Audio, CalculateMetadataFunction, continueRender, delayRender, Easing, interpolate,
  OffthreadVideo, random, Sequence, staticFile, useCurrentFrame,
} from "remotion";

type Anim = { kind: "corte" | "barrido-izq" | "barrido-der" | "zoom" | "golpe" | "fundido" | "sube"; frames: number };
export type GRShot = {
  src: string; from: number; dur: number;
  zoom?: [number, number];           // escala inicial → final (movimiento de cámara dentro de la toma)
  pan?: [number, number];            // desplazamiento horizontal % inicial → final
  inA?: Anim; outA?: Anim;
  sacude?: number;                   // cuadros de sacudida al entrar
  rgb?: number;                      // cuadros de separación RGB al entrar
};
type GRWord = { text: string; kind: "fina" | "clave" | "acento" };
export type GRText = { from: number; dur: number; lines: GRWord[][]; y: number; anim: "desenfoque" | "barrido" | "letras"; size?: number };
export type GRTrip = { from: number; dur: number; srcs: string[] };
export type GRProps = {
  durationInFrames: number; audio: string; shots: GRShot[]; texts: GRText[];
  flashes: { f: number; frames: number; peak?: number }[];
  leaks: { f: number; frames: number }[];
  strobes: { f: number; frames: number }[];
  trips: GRTrip[]; fadeIn?: number; fadeOut?: number;
};

export const calcGarceRitmo: CalculateMetadataFunction<GRProps> = ({ props }) => ({
  durationInFrames: props.durationInFrames, fps: 30, width: 1080, height: 1920,
});

const FONTS = [
  { family: "Poppins", weight: 300, style: "normal", src: "replica/fonts/poppins-latin-300-normal.woff" },
  { family: "Poppins", weight: 700, style: "normal", src: "replica/fonts/poppins-latin-700-normal.woff" },
  { family: "Poppins", weight: 800, style: "normal", src: "replica/fonts/poppins-latin-800-normal.woff" },
  { family: "Playfair Display", weight: 600, style: "italic", src: "replica/fonts/playfair-display-latin-600-italic.woff" },
];
let fontsReady = false;
const useFonts = () => {
  const [h] = React.useState(() => delayRender("fuentes"));
  React.useEffect(() => {
    if (fontsReady) { continueRender(h); return; }
    Promise.all(FONTS.map((f) => new FontFace(f.family, `url(${staticFile(f.src)})`, { weight: String(f.weight), style: f.style }).load()
      .then((ff) => document.fonts.add(ff))))
      .then(() => { fontsReady = true; continueRender(h); }).catch((e) => { console.error(e); continueRender(h); });
  }, [h]);
};

const outQ = Easing.bezier(0.15, 0.85, 0.25, 1);
const inQ = Easing.bezier(0.6, 0, 0.9, 0.4);
const inout = Easing.bezier(0.45, 0, 0.25, 1);
const cl = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;

// ---------- una toma con su entrada/salida ----------
const Shot: React.FC<{ s: GRShot; id: string }> = ({ s, id }) => {
  const f = useFrame0();
  const p = s.dur > 1 ? f / (s.dur - 1) : 0;
  let sc = interpolate(p, [0, 1], s.zoom ?? [1.04, 1.1], { ...cl, easing: inout });
  let x = interpolate(p, [0, 1], s.pan ?? [0, 0], { ...cl, easing: inout });
  let y = 0, blurX = 0, blur = 0, op = 1, bright = 1;
  const a = s.inA;
  if (a && a.kind !== "corte" && f < a.frames) {
    const k = interpolate(f, [0, a.frames], [0, 1], { ...cl, easing: outQ });
    if (a.kind === "barrido-izq" || a.kind === "barrido-der") {
      const d = a.kind === "barrido-izq" ? 1 : -1;
      x += d * 38 * (1 - k); blurX = 90 * (1 - k); sc *= 1 + 0.08 * (1 - k);
    } else if (a.kind === "zoom") { sc *= 1 + 0.55 * (1 - k); blur = 22 * (1 - k); bright = 1 + 0.35 * (1 - k); }
    else if (a.kind === "golpe") { sc *= 1 + 0.16 * (1 - k); }
    else if (a.kind === "fundido") { op = k; }
    else if (a.kind === "sube") { y = 30 * (1 - k); blur = 14 * (1 - k); sc *= 1 + 0.1 * (1 - k); }
  }
  const b = s.outA;
  if (b && b.kind !== "corte" && f >= s.dur - b.frames) {
    const k = interpolate(f, [s.dur - b.frames - 1, s.dur - 1], [0, 1], { ...cl, easing: inQ });
    if (b.kind === "barrido-izq" || b.kind === "barrido-der") {
      const d = b.kind === "barrido-izq" ? -1 : 1;
      x += d * 38 * k; blurX = Math.max(blurX, 90 * k); sc *= 1 + 0.08 * k;
    } else if (b.kind === "zoom") { sc *= 1 + 0.7 * k; blur = Math.max(blur, 26 * k); bright = 1 + 0.4 * k; }
    else if (b.kind === "fundido") { op *= 1 - k; }
    else if (b.kind === "sube") { y -= 30 * k; blur = Math.max(blur, 14 * k); }
  }
  if (s.sacude && f < s.sacude) {
    const amp = 26 * (1 - f / s.sacude);
    x += (random(id + "x" + f) - 0.5) * amp * 0.12; y += (random(id + "y" + f) - 0.5) * amp * 0.12;
    sc *= 1.04;
  }
  const rgb = s.rgb && f < s.rgb ? 26 * (1 - f / s.rgb) : 0;
  const filters = [blurX > 0.5 ? `url(#bx-${id})` : "", rgb > 0.5 ? `url(#rgb-${id})` : "", blur > 0.3 ? `blur(${blur}px)` : "",
    bright !== 1 ? `brightness(${bright})` : ""].filter(Boolean).join(" ");
  return (
    <AbsoluteFill style={{ overflow: "hidden", opacity: op }}>
      <svg width="0" height="0" style={{ position: "absolute" }}>
        <filter id={`bx-${id}`} x="-10%" y="0" width="120%" height="100%"><feGaussianBlur stdDeviation={`${blurX} 0`} /></filter>
        <filter id={`rgb-${id}`} x="0" y="0" width="100%" height="100%" colorInterpolationFilters="sRGB">
          <feColorMatrix in="SourceGraphic" type="matrix" values="1 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 1 0" result="r" />
          <feOffset in="r" dx={rgb} dy={rgb * 0.25} result="r2" />
          <feColorMatrix in="SourceGraphic" type="matrix" values="0 0 0 0 0  0 1 0 0 0  0 0 0 0 0  0 0 0 1 0" result="g" />
          <feColorMatrix in="SourceGraphic" type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 1 0 0  0 0 0 1 0" result="b" />
          <feOffset in="b" dx={-rgb} dy={-rgb * 0.25} result="b2" />
          <feBlend in="r2" in2="g" mode="screen" result="rg" />
          <feBlend in="rg" in2="b2" mode="screen" />
        </filter>
      </svg>
      <AbsoluteFill style={{ transform: `translate(${x}%, ${y}px) scale(${sc})`, filter: filters || undefined }}>
        <OffthreadVideo src={staticFile(s.src)} muted style={{ width: "100%", height: "100%", objectFit: "cover" }} />
      </AbsoluteFill>
    </AbsoluteFill>
  );
};
const useFrame0 = () => useCurrentFrame();

// ---------- tríptico: tres franjas verticales que entran escalonadas ----------
const Trip: React.FC<{ t: GRTrip }> = ({ t }) => {
  const f = useFrame0();
  const out = interpolate(f, [t.dur - 5, t.dur - 1], [0, 1], { ...cl, easing: inQ });
  return (
    <AbsoluteFill style={{ background: "#0d0c0a" }}>
      {t.srcs.map((src, i) => {
        const k = interpolate(f, [i * 3, i * 3 + 9], [0, 1], { ...cl, easing: outQ });
        const dir = i % 2 === 0 ? 1 : -1;
        return (
          <div key={i} style={{
            position: "absolute", top: 0, bottom: 0, left: i * 364, width: 352, overflow: "hidden",
            transform: `translateY(${dir * 100 * (1 - k) + (i - 1) * -40 * out}%)`, opacity: 1 - out * 0.2,
          }}>
            <div style={{ position: "absolute", top: 0, bottom: 0, left: -364, width: 1080, transform: `scale(${1.08 - 0.06 * (f / t.dur)})` }}>
              <OffthreadVideo src={staticFile(src)} muted style={{ width: "100%", height: "100%", objectFit: "cover" }} />
            </div>
          </div>
        );
      })}
    </AbsoluteFill>
  );
};

// ---------- títulos ----------
const WORD_STYLE: Record<GRWord["kind"], React.CSSProperties> = {
  fina: { fontFamily: "Poppins", fontWeight: 300, letterSpacing: "0.02em" },
  clave: { fontFamily: "Poppins", fontWeight: 800, letterSpacing: "0.01em", textTransform: "uppercase" },
  acento: { fontFamily: "Playfair Display", fontStyle: "italic", fontWeight: 600 },
};
// clave en amarillo tornasol tipo mica de visor (pedido del cliente, el mismo de los videos hablados): degradado con reflejo que corre
const KEY_GRAD = "linear-gradient(100deg, #F2FF00 0%, #FFF200 16%, #FFFCB0 28%, #FFE100 40%, #DFFF2A 56%, #FFF200 70%, #FFFEE0 80%, #F2FF00 100%)";
const KEY_GLOW = "drop-shadow(0 0 10px rgba(255,236,0,0.45)) drop-shadow(0 2px 3px rgba(0,0,0,0.55)) drop-shadow(0 4px 12px rgba(0,0,0,0.5))";
const Title: React.FC<{ t: GRText }> = ({ t }) => {
  const f = useFrame0();
  const size = t.size ?? 86;
  const exitK = interpolate(f, [t.dur - 7, t.dur - 1], [0, 1], { ...cl, easing: inQ });
  let wi = 0;
  return (
    <AbsoluteFill style={{ alignItems: "center", justifyContent: "flex-start" }}>
      <div style={{ position: "absolute", top: `${t.y * 100}%`, transform: "translateY(-50%)", width: "100%", textAlign: "center",
        color: "#fff", textShadow: "0 3px 18px rgba(0,0,0,0.62), 0 1px 4px rgba(0,0,0,0.45)", opacity: 1 - exitK,
        filter: exitK > 0.02 ? `blur(${exitK * 10}px)` : undefined }}>
        {t.lines.map((ln, li) => (
          <div key={li} style={{ lineHeight: 1.05, marginTop: li ? 6 : 0 }}>
            {ln.map((w, i) => {
              const d = wi++ * 3;
              const k = interpolate(f, [d, d + 10], [0, 1], { ...cl, easing: outQ });
              const ks = w.kind === "clave" ? 1.4 : w.kind === "acento" ? 1.12 : 1.0;
              let st: React.CSSProperties = { display: "inline-block", margin: "0 0.14em", fontSize: size * ks, ...WORD_STYLE[w.kind] };
              if (t.anim === "desenfoque") st = { ...st, opacity: k, filter: `blur(${(1 - k) * 14}px)`, letterSpacing: `${0.02 + (1 - k) * 0.35}em`, transform: `scale(${1 + 0.1 * (1 - k)})` };
              else if (t.anim === "barrido") st = { ...st, clipPath: `inset(0 ${(1 - k) * 100}% 0 0)`, transform: `translateX(${(1 - k) * -18}px)` };
              else st = { ...st, opacity: k, transform: `translateY(${(1 - k) * 40}px) scale(${0.9 + 0.1 * k})` };
              if (w.kind === "clave") {
                const shine = `${110 - (((f / 30) * 18) % 160)}% 0`;
                st = { ...st, backgroundImage: KEY_GRAD, backgroundSize: "260% 100%", backgroundPosition: shine, WebkitBackgroundClip: "text",
                  backgroundClip: "text", color: "transparent", WebkitTextFillColor: "transparent", textShadow: "none", opacity: (st.opacity as number ?? 1) * 0.92,
                  filter: [st.filter, KEY_GLOW].filter(Boolean).join(" "), padding: "0.12em 0.06em 0.26em", margin: "-0.12em 0.08em -0.26em" };
              }
              return <span key={i} style={st}>{w.text}</span>;
            })}
          </div>
        ))}
      </div>
    </AbsoluteFill>
  );
};

const Leak: React.FC<{ frames: number }> = ({ frames }) => {
  const f = useFrame0(); const k = f / Math.max(1, frames - 1);
  const a = Math.sin(Math.PI * k);
  return (
    <AbsoluteFill style={{ mixBlendMode: "screen", opacity: 0.85 * a, pointerEvents: "none",
      background: `radial-gradient(ellipse 60% 45% at ${-10 + 120 * k}% ${30 + 20 * k}%, rgba(255,170,80,0.95), rgba(255,120,60,0.35) 45%, rgba(0,0,0,0) 75%),
                   radial-gradient(ellipse 40% 60% at ${110 - 90 * k}% ${75 - 25 * k}%, rgba(255,210,140,0.8), rgba(0,0,0,0) 70%)` }} />
  );
};
const Flash: React.FC<{ frames: number; peak: number }> = ({ frames, peak }) => {
  const f = useFrame0();
  const o = interpolate(f, [0, 1, frames], [peak, peak * 0.85, 0], { ...cl, easing: outQ });
  return <AbsoluteFill style={{ background: "#fff", opacity: o, mixBlendMode: "screen" }} />;
};
const Strobe: React.FC = () => {
  const f = useFrame0();
  return <AbsoluteFill style={{ background: "#fff", opacity: f % 4 < 1 ? 0.55 : 0, mixBlendMode: "screen" }} />;
};

export const GarceRitmo: React.FC<GRProps> = (p) => {
  useFonts();
  const f = useCurrentFrame();
  const fin = p.fadeIn ?? 0, fout = p.fadeOut ?? 0;
  const black = Math.max(fin ? interpolate(f, [0, fin], [1, 0], cl) : 0,
    fout ? interpolate(f, [p.durationInFrames - fout, p.durationInFrames - 1], [0, 1], cl) : 0);
  return (
    <AbsoluteFill style={{ background: "#000" }}>
      {p.shots.map((s, i) => (
        <Sequence key={"s" + i} from={s.from} durationInFrames={s.dur} layout="none"><Shot s={s} id={"s" + i} /></Sequence>
      ))}
      {p.trips.map((t, i) => (<Sequence key={"t" + i} from={t.from} durationInFrames={t.dur}><Trip t={t} /></Sequence>))}
      {p.leaks.map((l, i) => (<Sequence key={"l" + i} from={l.f} durationInFrames={l.frames}><Leak frames={l.frames} /></Sequence>))}
      {p.strobes.map((l, i) => (<Sequence key={"st" + i} from={l.f} durationInFrames={l.frames}><Strobe /></Sequence>))}
      {p.flashes.map((l, i) => (<Sequence key={"fl" + i} from={l.f} durationInFrames={l.frames}><Flash frames={l.frames} peak={l.peak ?? 0.9} /></Sequence>))}
      {p.texts.map((t, i) => (<Sequence key={"tx" + i} from={t.from} durationInFrames={t.dur}><Title t={t} /></Sequence>))}
      <AbsoluteFill style={{ background: "#000", opacity: black }} />
      {p.audio ? <Audio src={staticFile(p.audio)} /> : null}
    </AbsoluteFill>
  );
};
