// Joyería Paco .925 — "El mundo de la plata" v3 (dic 2026): estilo editorial/cinematográfico pedido por el cliente
// (referencias: tipografía cinética de documental, objetos reales con sombra sobre pared con luz de ventana, museo con
// lámpara de cuadro). Escenarios 3D de sfx/paco_blender3.py:
//   · "shot": video de fondo + TEXTO GIGANTE + la pieza recortada encima (webm con alfa) → el texto queda DETRÁS de la joya.
//   · "plate": pared fija con objetos recortados (PNG) que entran con resorte, flotan y proyectan sombra.
// Subtítulos cinéticos (palabras que emergen de una máscara, claves en serif itálica dorada), capítulos tipo rótulo de
// documental, notas de papel con cinta, trazos de marcador animados, grano de película, viñeta y transiciones con golpe.
// Tiempos: sfx/paco_specs3.py. Audio: sfx/paco_mezcla.py (render mudo).
import React from "react";
import {
  AbsoluteFill, CalculateMetadataFunction, Easing, Img, OffthreadVideo, Sequence, continueRender, delayRender, interpolate, random,
  spring, staticFile, useCurrentFrame, useVideoConfig,
} from "remotion";

declare global {
  interface Window { __paco3Fonts?: boolean }
}
if (typeof window !== "undefined" && !window.__paco3Fonts) {
  window.__paco3Fonts = true;
  const h = delayRender("fuentes Paco v3");
  Promise.all([
    new FontFace("P3Anton", `url(${staticFile("paco/fonts/anton.woff2")})`),
    new FontFace("P3Serif", `url(${staticFile("paco/fonts/playfair-700-italic.woff2")})`, { style: "italic", weight: "700" }),
    new FontFace("P3SerifI", `url(${staticFile("paco/fonts/playfair-400-italic.woff2")})`, { style: "italic", weight: "400" }),
    new FontFace("P3SerifB", `url(${staticFile("paco/fonts/playfair-900-normal.woff2")})`, { weight: "900" }),
    new FontFace("P3Sans", `url(${staticFile("paco/fonts/inter-700-normal.woff2")})`, { weight: "700" }),
    new FontFace("P3SansX", `url(${staticFile("paco/fonts/inter-900-normal.woff2")})`, { weight: "900" }),
    new FontFace("P3SansR", `url(${staticFile("paco/fonts/inter-400-normal.woff2")})`, { weight: "400" }),
  ].map((f) => f.load().then((x) => document.fonts.add(x))))
    .then(() => continueRender(h))
    .catch(() => continueRender(h));
}

const ANTON = "P3Anton, Impact, sans-serif";
const SERIF = "P3Serif, Georgia, serif";
const SERIF_I = "P3SerifI, Georgia, serif";
const SANS = "P3Sans, Arial, sans-serif";
const SANSX = "P3SansX, Arial, sans-serif";
const GOLD = "#d4af37";
const GOLD2 = "#f3d97a";
const GOLD_GRAD = `linear-gradient(180deg, #fff1b8 0%, ${GOLD2} 35%, ${GOLD} 70%, #9c7a1c 100%)`;
const CREAM = "#f3ece0";
const INK = "#141210";
const RED = "#d8362b";
const SHOT_S = 4; // cada toma 3D dura 4 s a velocidad normal

type W = { w: string; s: number; e: number; sent: number };
type Depth = { text: string; at?: number; color?: string; y?: number; sub?: string; size?: number };
// foto real en B/N: "marco" = copia impresa con borde blanco; "recorte" = PNG recortado con contorno de papel
type Foto = { img: string; x: number; y: number; w: number; at: number; until?: number; rot?: number; kind?: "marco" | "recorte"; from?: "izq" | "der" | "abajo"; caption?: string };
type Obj = { img: string; x: number; y: number; w: number; at: number; rot?: number; label?: string; labelAt?: number; dark?: boolean };
type Scene = {
  at: number; until: number; kind: "shot" | "plate"; src?: string; fg?: string; img?: string; depth?: Depth;
  zoom?: [number, number]; objects?: Obj[]; photos?: Foto[]; dim?: number; logo?: { src: string; track: number[][] }; enter?: Trans; rate?: number;
};
type Item = { type: string; at: number; until: number; [k: string]: any };
export type Paco3Props = {
  voz: string; offset: number; duration: number; words: W[]; keywords: string[]; scenes: Scene[]; items: Item[];
  chapters: { at: number; until: number; n: string; label: string }[]; episode?: string; capY?: { at: number; until: number; y: number }[];
};
export const calcPaco3: CalculateMetadataFunction<Paco3Props> = ({ props }) => ({ durationInFrames: Math.ceil(props.duration * 30) });

const useT = () => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  return { f, fps, t: f / fps };
};
const sp = (f: number, fps: number, at: number, damping = 14, mass = 0.7) => spring({ frame: f - at * fps, fps, config: { damping, mass } });
const clamp = { extrapolateLeft: "clamp" as const, extrapolateRight: "clamp" as const };
const life = (f: number, fps: number, at: number, until: number) =>
  Math.min(sp(f, fps, at), interpolate(f / fps, [until - 0.25, until], [1, 0], clamp));
const norm = (s: string) => s.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/[^a-z0-9.ñ]/g, "");
const src = (p: string) => staticFile(p);

// ───────────── escenas ─────────────
const DepthText: React.FC<{ d: Depth; t: number; f: number; fps: number }> = ({ d, t, f, fps }) => {
  const at = d.at ?? 0;
  if (t < at - 0.05) return null;
  const letters = d.text.split("");
  const size = d.size ?? Math.min(520, 980 / (0.6 * Math.max(3, d.text.length)));
  const slow = interpolate(t - at, [0, 4], [1.08, 1.0], clamp);
  return (
    <div style={{ position: "absolute", left: 0, right: 0, top: (d.y ?? 960) - size * 0.62, textAlign: "center", transform: `scale(${slow})` }}>
      {d.sub ? (
        <div style={{ fontFamily: SERIF, fontStyle: "italic", fontSize: size * 0.2, color: d.color ?? CREAM, opacity: sp(f, fps, at + 0.15) * 0.9, marginBottom: -size * 0.08 }}>{d.sub}</div>
      ) : null}
      <div style={{ fontFamily: ANTON, fontSize: size, lineHeight: 1, letterSpacing: size * 0.01, whiteSpace: "nowrap" }}>
        {letters.map((ch, i) => {
          const p = sp(f, fps, at + i * 0.035, 16);
          return (
            <span key={i} style={{ display: "inline-block", overflow: "hidden", verticalAlign: "top", height: size * 1.02 }}>
              <span style={{ display: "inline-block", color: d.color ?? CREAM, transform: `translateY(${(1 - p) * 105}%)` }}>{ch === " " ? "\u00a0" : ch}</span>
            </span>
          );
        })}
      </div>
    </div>
  );
};

type Trans = "golpe" | "barrido" | "corte" | "empuje" | "cortina" | "iris" | "subir" | "giro";
const CICLO: Trans[] = ["empuje", "barrido", "cortina", "golpe", "iris", "subir", "giro", "barrido", "empuje", "cortina", "iris", "giro"];
const SOLAPE = 10; // cuadros que la escena entrante se encima sobre la anterior

const Escena: React.FC<{ s: Scene; idx: number; pre: number }> = ({ s, idx, pre }) => {
  const { f: f0, fps } = useT();
  const f = f0 - pre;
  const t = f / fps; // tiempo dentro de la escena (0 = corte nominal)
  const dur = s.until - s.at;
  const z = s.zoom ?? [1.0, 1.06];
  const k = interpolate(t, [0, dur], z, clamp);
  const enter: Trans = idx === 0 ? "corte" : s.enter ?? CICLO[(idx - 1) % CICLO.length];
  const e = pre > 0 ? Easing.bezier(0.7, 0, 0.2, 1)(Math.min(1, f0 / (pre + 6))) : sp(f0, fps, 0, 18, 0.6);
  const u = 1 - e;
  let tf = "", clip: string | undefined, blur = 0, op = 1;
  if (enter === "golpe") { tf = `scale(${1 + u * 0.16})`; blur = u * 14; op = Math.min(1, e * 3); }
  else if (enter === "barrido") { tf = `translateX(${u * 1080}px) skewX(${-u * 6}deg)`; blur = u * 10; }
  else if (enter === "empuje") { tf = `scale(${1 + u * 0.45})`; blur = u * 16; op = e; }
  else if (enter === "cortina") { const x = -40 + e * 180; clip = `polygon(${x - 60}% 0, 100% 0, 100% 100%, ${x - 100}% 100%)`; if (e >= 1) clip = undefined; }
  else if (enter === "iris") { clip = e >= 1 ? undefined : `circle(${e * 120}% at 50% 48%)`; tf = `scale(${1 + u * 0.12})`; }
  else if (enter === "subir") { tf = `translateY(${u * 1920}px)`; blur = u * 8; }
  else if (enter === "giro") { tf = `rotate(${-u * 14}deg) scale(${1 + u * 0.5})`; blur = u * 12; op = Math.min(1, e * 2); }
  // deriva continua de cámara para que nada quede quieto
  const dx = Math.sin(t * 0.7 + idx) * 14, dr = Math.sin(t * 0.5 + idx * 2) * 0.6;
  const rate = s.rate ?? Math.max(0.5, Math.min(1.4, SHOT_S / Math.max(0.5, dur)));
  return (
    <AbsoluteFill style={{ transform: `${tf} translateX(${dx}px) rotate(${dr}deg) scale(${k * 1.02})`, clipPath: clip, opacity: op,
      filter: blur > 0.3 ? `blur(${blur}px)` : undefined, overflow: "hidden" }}>
      {s.kind === "shot" && s.src ? <OffthreadVideo src={src(s.src)} playbackRate={rate} muted style={{ width: 1080, height: 1920, objectFit: "cover" }} /> : null}
      {s.kind === "plate" && s.img ? <Img src={src(s.img)} style={{ width: 1080, height: 1920, objectFit: "cover" }} /> : null}
      {s.kind === "shot" && s.logo ? <LogoVitrina l={s.logo} vt={Math.max(0, t) * rate} /> : null}
      {s.depth ? <DepthText d={s.depth} t={t} f={f} fps={fps} /> : null}
      {s.kind === "shot" && s.fg ? (
        <AbsoluteFill><OffthreadVideo src={src(s.fg)} transparent playbackRate={rate} muted style={{ width: 1080, height: 1920, objectFit: "cover" }} /></AbsoluteFill>
      ) : null}
      {(s.photos ?? []).map((ph, i) => <FotoC key={i} p={ph} t={t} f={f} fps={fps} />)}
      {(s.objects ?? []).map((o, i) => <Objeto key={i} o={o} t={t} f={f} fps={fps} />)}
      {s.dim ? <AbsoluteFill style={{ background: `rgba(0,0,0,${s.dim})` }} /> : null}
    </AbsoluteFill>
  );
};

const FotoC: React.FC<{ p: Foto; t: number; f: number; fps: number }> = ({ p, t, f, fps }) => {
  if (t < p.at - 0.05 || (p.until !== undefined && t > p.until + 0.4)) return null;
  const e = sp(f, fps, p.at, 16, 0.75);
  const out = p.until !== undefined ? interpolate(t, [p.until, p.until + 0.35], [0, 1], clamp) : 0;
  const d = p.from ?? "abajo";
  const off = (1 - e) + out;
  const tx = d === "izq" ? -off * 700 : d === "der" ? off * 700 : 0;
  const ty = d === "abajo" ? off * 900 : 0;
  const rot = (p.rot ?? 0) + (1 - e) * (d === "izq" ? -12 : 12) + Math.sin(t * 0.9 + p.x) * 0.8;
  const bob = Math.sin(t * 1.3 + p.y) * 6;
  const kb = 1.0 + Math.max(0, t - p.at) * 0.025; // Ken Burns dentro del marco
  const recorte = p.kind === "recorte";
  return (
    <div style={{ position: "absolute", left: p.x, top: p.y + bob, width: p.w, transform: `translate(${tx}px, ${ty}px) rotate(${rot}deg)`, opacity: Math.min(1, e * 2) * (1 - out) }}>
      {recorte ? (
        <Img src={src(p.img)} style={{ width: "100%", filter: "drop-shadow(0 0 0 #f3ece0) drop-shadow(5px 0 0 #f3ece0) drop-shadow(-5px 0 0 #f3ece0) drop-shadow(0 5px 0 #f3ece0) drop-shadow(0 -5px 0 #f3ece0) drop-shadow(0 22px 26px rgba(0,0,0,0.55))" }} />
      ) : (
        <div style={{ background: "#f3ece0", padding: "14px 14px 18px", boxShadow: "0 24px 40px rgba(0,0,0,0.5), 0 2px 4px rgba(0,0,0,0.3)" }}>
          <div style={{ overflow: "hidden", width: "100%" }}>
            <Img src={src(p.img)} style={{ width: "100%", display: "block", transform: `scale(${kb})` }} />
          </div>
          {p.caption ? <div style={{ fontFamily: SERIF, fontStyle: "italic", fontSize: 30, color: INK, marginTop: 8, textAlign: "center" }}>{p.caption}</div> : null}
        </div>
      )}
    </div>
  );
};

// Logo vectorial (SVG, sin fondo) montado sobre la vitrina vacía: sigue el rectángulo proyectado por Blender (15 fps)
const LogoVitrina: React.FC<{ l: { src: string; track: number[][] }; vt: number }> = ({ l, vt }) => {
  const n = l.track.length;
  const p = Math.max(0, Math.min(n - 1, vt * 15));
  const i = Math.min(n - 2, Math.floor(p)); const u = p - i;
  const r = l.track[i].map((v, k) => v + (l.track[i + 1][k] - v) * u);
  return (
    <Img src={src(l.src)} style={{ position: "absolute", left: r[0], top: r[1], width: r[2] - r[0], height: r[3] - r[1],
      filter: "drop-shadow(0 3px 4px rgba(0,0,0,0.55)) drop-shadow(0 0 18px rgba(243,217,122,0.12))" }} />
  );
};

const Objeto: React.FC<{ o: Obj; t: number; f: number; fps: number }> = ({ o, t, f, fps }) => {
  if (t < o.at - 0.05) return null;
  const p = sp(f, fps, o.at, 11, 0.8);
  const bob = Math.sin((t - o.at) * 1.6 + o.x) * 10;
  const r = (o.rot ?? 0) + Math.sin((t - o.at) * 1.1 + o.y) * 2.5 + (1 - p) * 25;
  const lp = o.labelAt != null && t >= o.labelAt ? sp(f, fps, o.labelAt, 14) : o.label ? sp(f, fps, o.at + 0.25, 14) : 0;
  return (
    <div style={{ position: "absolute", left: o.x - o.w / 2, top: o.y - o.w / 2, width: o.w, opacity: Math.min(1, p * 2) }}>
      <Img src={src(o.img)} style={{ width: o.w, height: o.w, objectFit: "contain", transform: `translateY(${(1 - p) * 140 + bob}px) rotate(${r}deg) scale(${0.55 + 0.45 * p})`,
        filter: "drop-shadow(38px 46px 26px rgba(30,20,10,0.42))" }} />
      {o.label ? (
        <div style={{ textAlign: "center", marginTop: -o.w * 0.08, opacity: lp, transform: `translateY(${(1 - lp) * 20}px)` }}>
          <span style={{ fontFamily: SERIF, fontStyle: "italic", fontSize: 50, color: o.dark ? INK : CREAM, textShadow: o.dark ? "none" : "0 4px 18px rgba(0,0,0,0.7)" }}>{o.label}</span>
        </div>
      ) : null}
    </div>
  );
};

const Escenas: React.FC<{ scenes: Scene[] }> = ({ scenes }) => {
  const { fps } = useVideoConfig();
  return (
    <>
      {scenes.map((s, i) => {
        const pre = i === 0 || s.enter === "corte" ? 0 : SOLAPE;
        const from = Math.round(s.at * fps) - pre;
        const d = Math.max(1, Math.round(s.until * fps) - from);
        return <Sequence key={i} from={from} durationInFrames={d}><Escena s={s} idx={i} pre={pre} /></Sequence>;
      })}
    </>
  );
};

// destello cálido en cada cambio de escena
const Destello: React.FC<{ at: number }> = ({ at }) => {
  const { t } = useT();
  const o = interpolate(t, [at - 0.04, at + 0.02, at + 0.3], [0, 0.75, 0], clamp);
  if (o <= 0) return null;
  return <AbsoluteFill style={{ background: "radial-gradient(circle at 50% 45%, rgba(255,236,200,1), rgba(255,200,120,0.4) 45%, transparent 75%)", opacity: o, mixBlendMode: "screen" }} />;
};

const Grano: React.FC = () => {
  const { f } = useT();
  const x = Math.floor(random(`gx${f}`) * 512), y = Math.floor(random(`gy${f}`) * 512);
  return (
    <AbsoluteFill style={{ backgroundImage: `url(${src("paco3/grano.png")})`, backgroundPosition: `${x}px ${y}px`, opacity: 0.13, mixBlendMode: "overlay", pointerEvents: "none" }} />
  );
};

const Atmosfera: React.FC = () => {
  const { t } = useT();
  const lx = 30 + Math.sin(t * 0.35) * 25;
  return (
    <>
      <AbsoluteFill style={{ background: `radial-gradient(ellipse at ${lx}% 8%, rgba(255,190,110,0.16), transparent 55%)`, mixBlendMode: "screen" }} />
      <AbsoluteFill style={{ background: "radial-gradient(ellipse at 50% 50%, transparent 55%, rgba(0,0,0,0.55) 100%)" }} />
      <AbsoluteFill style={{ background: "linear-gradient(180deg, rgba(0,0,0,0.5) 0%, transparent 22%, transparent 70%, rgba(0,0,0,0.55) 100%)" }} />
    </>
  );
};

// ───────────── marca ─────────────
const Marca: React.FC<{ duration: number; episode?: string }> = ({ duration, episode }) => {
  const { t } = useT();
  return (
    <AbsoluteFill style={{ pointerEvents: "none" }}>
      <div style={{ position: "absolute", top: 0, left: 0, height: 6, width: `${(t / duration) * 100}%`, background: GOLD_GRAD }} />
    </AbsoluteFill>
  );
};

// ───────────── subtítulos cinéticos ─────────────
const Subtitulos: React.FC<{ words: W[]; keys: string[]; capY?: Paco3Props["capY"] }> = ({ words, keys, capY }) => {
  const { f, fps, t } = useT();
  const pages: W[][] = [];
  let cur: W[] = [];
  words.forEach((w, i) => {
    cur.push(w);
    const nx = words[i + 1];
    if (/[.,;:?!]$/.test(w.w) || cur.length >= 4 || !nx || nx.sent !== w.sent || nx.s - w.e > 0.3) { pages.push(cur); cur = []; }
  });
  const idx = pages.findIndex((p, i) => t >= p[0].s - 0.08 && t < (pages[i + 1] ? pages[i + 1][0].s - 0.08 : p[p.length - 1].e + 0.5));
  if (idx < 0) return null;
  const pg = pages[idx];
  const y = (capY ?? []).find((c) => t >= c.at && t < c.until)?.y ?? 250;
  const out = interpolate(t, [pg[pg.length - 1].e + 0.3, pg[pg.length - 1].e + 0.5], [1, 0], clamp);
  return (
    <div style={{ position: "absolute", top: y, left: 70, right: 70, display: "flex", flexWrap: "wrap", justifyContent: "center", alignItems: "baseline", columnGap: 22, rowGap: 0, opacity: pages[idx + 1] ? 1 : out }}>
      {pg.map((w, i) => {
        const key = keys.includes(norm(w.w));
        const p = sp(f, fps, w.s - 0.06, 15, 0.6);
        const act = t >= w.s - 0.03 && t < w.e + 0.05;
        return (
          <span key={i} style={{ display: "inline-block", padding: key ? "0 6px" : 0, lineHeight: 1.15 }}>
            <span style={{
              // sin overflow:hidden (cortaba la "g" y recortaba la sombra en un rectángulo): sube, aparece y se enfoca
              display: "inline-block", opacity: Math.min(1, p * 1.6), transform: `translateY(${(1 - p) * 38}px) scale(${act ? 1.04 : 1})`,
              ...(key
                ? { fontFamily: SERIF, fontStyle: "italic", fontSize: 104, backgroundImage: GOLD_GRAD, WebkitBackgroundClip: "text", color: "transparent", padding: "0 0.1em 0.16em", margin: "0 -0.06em -0.16em", filter: `${p < 0.9 ? `blur(${(1 - p) * 6}px) ` : ""}drop-shadow(0 2px 2px rgba(0,0,0,0.55)) drop-shadow(0 0 16px rgba(0,0,0,0.35))` }
                : { fontFamily: SANSX, fontSize: 66, filter: p < 0.9 ? `blur(${(1 - p) * 6}px)` : undefined, color: act ? "#fff" : "rgba(255,255,255,0.92)", textShadow: "0 2px 3px rgba(0,0,0,0.5), 0 0 20px rgba(0,0,0,0.38)", letterSpacing: -1 }),
            }}>{w.w}</span>
          </span>
        );
      })}
    </div>
  );
};

// rótulo de capítulo: número gigante + línea que se dibuja; luego queda una etiqueta pequeña
const Capitulo: React.FC<{ c: { at: number; until: number; n: string; label: string } }> = ({ c }) => {
  const { f, fps, t } = useT();
  const big = Math.min(sp(f, fps, c.at, 16), interpolate(t, [c.at + 1.7, c.at + 2.1], [1, 0], clamp));
  const line = interpolate(t, [c.at + 0.1, c.at + 0.7], [0, 1], clamp);
  const small = Math.min(interpolate(t, [c.at + 1.9, c.at + 2.3], [0, 1], clamp), interpolate(t, [c.until - 0.25, c.until], [1, 0], clamp));
  return (
    <>
      {big > 0.01 ? (
        <div style={{ position: "absolute", left: 70, top: 1440, opacity: big, transform: `translateX(${(1 - big) * -60}px)` }}>
          <div style={{ display: "flex", alignItems: "flex-end", gap: 26 }}>
            <div style={{ fontFamily: ANTON, fontSize: 190, lineHeight: 0.85, backgroundImage: GOLD_GRAD, WebkitBackgroundClip: "text", color: "transparent" }}>{c.n.padStart(2, "0")}</div>
            <div style={{ paddingBottom: 14 }}>
              <div style={{ width: 380 * line, height: 5, background: RED, marginBottom: 14 }} />
              <div style={{ fontFamily: SANSX, fontSize: 38, letterSpacing: 4, color: "#fff", textShadow: "0 4px 16px rgba(0,0,0,0.8)", maxWidth: 640 }}>{c.label}</div>
            </div>
          </div>
        </div>
      ) : null}
      {small > 0.01 ? (
        <div style={{ position: "absolute", left: 48, top: 150, opacity: small, display: "flex", alignItems: "center", gap: 12, fontFamily: SANS, fontSize: 24, letterSpacing: 4, color: "#fff", textShadow: "0 2px 10px rgba(0,0,0,0.7)" }}>
          <span style={{ fontFamily: ANTON, fontSize: 34, color: GOLD2, letterSpacing: 1 }}>{c.n.padStart(2, "0")}</span>
          <span style={{ width: 30, height: 2, background: GOLD2 }} />
          {c.label}
        </div>
      ) : null}
    </>
  );
};

// ───────────── piezas gráficas ─────────────
const Papel: React.FC<{ children: React.ReactNode; rot?: number; style?: React.CSSProperties; tape?: boolean }> = ({ children, rot = -2, style, tape = true }) => (
  <div style={{ position: "relative", background: `linear-gradient(170deg, #faf5ea, ${CREAM} 60%, #e6dccb)`, borderRadius: 6, padding: "30px 38px",
    boxShadow: "0 30px 50px rgba(0,0,0,0.45), 0 2px 0 rgba(255,255,255,0.6) inset", transform: `rotate(${rot}deg)`, color: INK, ...style }}>
    {tape ? <div style={{ position: "absolute", top: -22, left: "50%", width: 150, height: 44, marginLeft: -75, background: "rgba(240,228,190,0.75)", transform: "rotate(3deg)", boxShadow: "0 2px 6px rgba(0,0,0,0.15)" }} /> : null}
    {children}
  </div>
);

// trazo de marcador (círculo, tachado, subrayado, flecha) que se dibuja
const Trazo: React.FC<{ d: string; at: number; dur?: number; w: number; h: number; color?: string; width?: number; style?: React.CSSProperties }> = ({ d, at, dur = 0.45, w, h, color = RED, width = 12, style }) => {
  const { t } = useT();
  const p = interpolate(t, [at, at + dur], [0, 1], clamp);
  if (p <= 0) return null;
  return (
    <svg width={w} height={h} viewBox={`0 0 ${w} ${h}`} style={{ position: "absolute", overflow: "visible", ...style }}>
      <path d={d} fill="none" stroke={color} strokeWidth={width} strokeLinecap="round" strokeLinejoin="round" pathLength={1} strokeDasharray="1 1" strokeDashoffset={1 - p} />
    </svg>
  );
};

const Sello: React.FC<{ it: Item }> = ({ it }) => {
  const { f, fps, t } = useT();
  const o = life(f, fps, it.at, it.until);
  return (
    <div style={{ position: "absolute", top: it.y ?? 1380, width: "100%", textAlign: "center", opacity: o }}>
      <div style={{ position: "relative", display: "inline-block", padding: "10px 40px" }}>
        <span style={{ fontFamily: ANTON, fontSize: 110, color: RED, letterSpacing: 2, display: "inline-block", transform: `rotate(-4deg) scale(${interpolate(sp(f, fps, it.at, 9), [0, 1], [1.8, 1])})` }}>{it.text}</span>
        <Trazo d="M30 70 C 40 -10, 560 -20, 600 60 C 630 140, 60 160, 20 90" at={it.at + 0.25} w={640} h={150} style={{ left: -10, top: -8 }} />
      </div>
      {t < 0 ? null : null}
    </div>
  );
};

const Encuesta: React.FC<{ it: Item }> = ({ it }) => {
  const { f, fps, t } = useT();
  const o = life(f, fps, it.at, it.until);
  const pick = t >= it.pickAt ? sp(f, fps, it.pickAt, 12) : 0;
  return (
    <div style={{ position: "absolute", right: 60, top: it.y ?? 1240, opacity: o, transform: `translateY(${(1 - o) * 80}px)` }}>
      <Papel rot={3} style={{ width: 480, padding: "26px 30px" }}>
        <div style={{ fontFamily: SERIF, fontStyle: "italic", fontSize: 44 }}>{it.q}</div>
        {[it.a1, it.a2].map((x: string, i: number) => (
          <div key={i} style={{ marginTop: 16, display: "flex", alignItems: "center", gap: 14, fontFamily: SANSX, fontSize: 30 }}>
            <div style={{ position: "relative", width: 42, height: 42, border: `3px solid ${INK}`, borderRadius: 8 }}>
              {i === 0 && pick > 0 ? <Trazo d="M6 22 L 17 34 L 40 4" at={it.pickAt} dur={0.25} w={44} h={40} width={7} style={{ left: 0, top: 0 }} /> : null}
            </div>
            {x}
          </div>
        ))}
        <div style={{ marginTop: 16, fontFamily: SANS, fontSize: 24, color: "#7a5b10" }}>Cuéntanos en comentarios ↓</div>
      </Papel>
    </div>
  );
};

const Titulo: React.FC<{ it: Item }> = ({ it }) => {
  const { f, fps, t } = useT();
  const o = life(f, fps, it.at, it.until);
  const line = interpolate(t, [it.at + 0.2, it.at + 0.8], [0, 1], clamp);
  return (
    <div style={{ position: "absolute", top: it.y ?? 1330, width: "100%", textAlign: "center", opacity: o }}>
      <div style={{ fontFamily: SANS, fontSize: 26, letterSpacing: 10, color: GOLD2 }}>{it.kicker}</div>
      <div style={{ margin: "18px auto", width: 460 * line, height: 3, background: GOLD_GRAD }} />
      <div style={{ fontFamily: SERIF, fontStyle: "italic", fontSize: 88, lineHeight: 1.05, color: "#fff", padding: "0 80px", textShadow: "0 8px 30px rgba(0,0,0,0.8)", transform: `translateY(${(1 - o) * 30}px)` }}>{it.title}</div>
    </div>
  );
};

const Formula: React.FC<{ it: Item }> = ({ it }) => {
  const { f, fps } = useT();
  const o = life(f, fps, it.at, it.until);
  return (
    <div style={{ position: "absolute", top: it.y ?? 1390, width: "100%", display: "flex", justifyContent: "center", opacity: o, transform: `translateY(${(1 - o) * 90}px)` }}>
      <Papel rot={-3}>
        <div style={{ fontFamily: SERIF_I, fontStyle: "italic", fontSize: 88, lineHeight: 1 }}>{it.text}</div>
        <div style={{ marginTop: 10, fontFamily: SANS, fontSize: 30, color: "#5b4a30" }}>{it.sub}</div>
      </Papel>
    </div>
  );
};

const Particulas: React.FC<{ it: Item }> = ({ it }) => {
  const { f, fps, t } = useT();
  const o = life(f, fps, it.at, it.until);
  const n = 16;
  return (
    <AbsoluteFill style={{ opacity: o }}>
      {Array.from({ length: n }).map((_, i) => {
        const a = random(`pa${i}`) * Math.PI * 2;
        const r0 = 620 + random(`pr${i}`) * 260;
        const sp_ = 0.18 + random(`ps${i}`) * 0.12;
        const u = ((t - it.at) * sp_ + random(`po${i}`)) % 1;
        const r = r0 * (1 - u * 0.78);
        const x = 540 + Math.cos(a) * r, y = 930 + Math.sin(a) * r * 0.9;
        const al = Math.sin(u * Math.PI);
        return (
          <div key={i} style={{ position: "absolute", left: x - 34, top: y - 34, width: 68, height: 68, borderRadius: 34, opacity: al,
            background: "radial-gradient(circle at 35% 30%, #fff3b0, #d8a92a 60%, #7d5a10)", boxShadow: "0 0 26px rgba(240,200,80,0.7)",
            display: "flex", alignItems: "center", justifyContent: "center", fontFamily: SANSX, fontSize: 34, color: "#3a2900" }}>S</div>
        );
      })}
    </AbsoluteFill>
  );
};

const Nota: React.FC<{ it: Item }> = ({ it }) => {
  const { f, fps } = useT();
  const o = life(f, fps, it.at, it.until);
  return (
    <div style={{ position: "absolute", top: it.y ?? 1460, left: it.x ?? 70, opacity: o, transform: `translateX(${(1 - o) * -80}px)` }}>
      <Papel rot={it.rot ?? -2} style={{ maxWidth: 700, padding: "22px 30px" }}>
        <div style={{ fontFamily: SANS, fontSize: 22, letterSpacing: 4, color: "#8a6a14" }}>{it.kicker ?? "DATO DE EXPERTO · PACO .925"}</div>
        <div style={{ fontFamily: SERIF, fontStyle: "italic", fontSize: 50, lineHeight: 1.1, marginTop: 6 }}>{it.text}</div>
      </Papel>
    </div>
  );
};

const Flecha: React.FC<{ it: Item }> = ({ it }) => {
  const { f, fps, t } = useT();
  const o = life(f, fps, it.at, it.until);
  return (
    <div style={{ position: "absolute", left: 0, top: it.y ?? 1520, width: "100%", opacity: o }}>
      <div style={{ textAlign: "center", fontFamily: ANTON, fontSize: 92, color: it.dark ? INK : CREAM, letterSpacing: 1, transform: `scale(${0.8 + 0.2 * sp(f, fps, it.at, 10)})` }}>{it.text}</div>
      <Trazo d="M140 40 C 400 90, 700 90, 940 20" at={it.at + 0.15} w={1080} h={120} style={{ left: 0, top: 110 }} />
      {t > 0 ? null : null}
    </div>
  );
};

const Comparar: React.FC<{ it: Item }> = ({ it }) => {
  const { f, fps, t } = useT();
  const o = life(f, fps, it.at, it.until);
  const day = Math.round(interpolate(t, [it.at, it.until - 0.4], [1, 30], clamp));
  const fast = t >= it.fastAt ? sp(f, fps, it.fastAt, 10) : 0;
  const L: React.FC<{ x: number; text: string }> = ({ x, text }) => (
    <div style={{ position: "absolute", left: x, top: 1330, width: 540, textAlign: "center" }}>
      <span style={{ fontFamily: SERIF, fontStyle: "italic", fontSize: 62, color: CREAM, textShadow: "0 4px 16px rgba(0,0,0,0.7)" }}>{text}</span>
    </div>
  );
  return (
    <AbsoluteFill style={{ opacity: o }}>
      <L x={0} text={it.la} />
      <L x={540} text={it.lb} />
      <div style={{ position: "absolute", left: 539, top: 560, height: 900 * sp(f, fps, it.at, 20), width: 2, background: "rgba(243,236,224,0.5)" }} />
      <div style={{ position: "absolute", top: 1660, width: "100%", textAlign: "center" }}>
        <Papel rot={-1} tape={false} style={{ display: "inline-block", padding: "12px 30px" }}>
          <span style={{ fontFamily: SANSX, fontSize: 34 }}>Misma pieza · día </span>
          <span style={{ fontFamily: ANTON, fontSize: 48, color: RED }}>{day}</span>
        </Papel>
      </div>
      {fast > 0 ? (
        <div style={{ position: "absolute", left: 600, top: 600, transform: `rotate(-8deg) scale(${interpolate(fast, [0, 1], [1.8, 1])})`, opacity: Math.min(1, fast * 2) }}>
          <span style={{ fontFamily: ANTON, fontSize: 76, color: RED, border: `6px solid ${RED}`, padding: "4px 20px", borderRadius: 8, background: "rgba(243,236,224,0.85)" }}>MÁS RÁPIDO</span>
        </div>
      ) : null}
    </AbsoluteFill>
  );
};

const Sello925: React.FC<{ it: Item }> = ({ it }) => {
  const { f, fps, t } = useT();
  const o = life(f, fps, it.at, it.until);
  const c = it.colorAt != null && t >= it.colorAt ? sp(f, fps, it.colorAt, 14) : 0;
  return (
    <div style={{ position: "absolute", top: it.y ?? 1400, width: "100%", display: "flex", justifyContent: "center", opacity: o, transform: `translateY(${(1 - o) * 80}px)` }}>
      <Papel rot={2}>
        <div style={{ fontFamily: ANTON, fontSize: 70, lineHeight: 1 }}>{it.sub}</div>
        <div style={{ fontFamily: SERIF, fontStyle: "italic", fontSize: 44, marginTop: 8, color: c > 0.5 ? RED : "#5b4a30" }}>{it.sub2 ?? (c > 0.5 ? "y también puede oscurecerse" : "la más usada en joyería")}</div>
      </Papel>
    </div>
  );
};

const Chat: React.FC<{ it: Item }> = ({ it }) => {
  const { f, fps, t } = useT();
  const o = life(f, fps, it.at, it.until);
  const r = t >= it.rAt ? sp(f, fps, it.rAt, 12) : 0;
  const typing = t >= it.at + 0.6 && t < it.rAt;
  const B: React.FC<{ me?: boolean; p: number; children: React.ReactNode }> = ({ me, p, children }) => (
    <div style={{ display: "flex", justifyContent: me ? "flex-end" : "flex-start", marginTop: 18, opacity: Math.min(1, p * 1.5), transform: `translateY(${(1 - p) * 30}px)` }}>
      <div style={{ maxWidth: 680, padding: "22px 28px", borderRadius: 34, borderBottomRightRadius: me ? 8 : 34, borderBottomLeftRadius: me ? 34 : 8,
        background: me ? GOLD_GRAD : "#fff", color: INK, fontFamily: SANSX, fontSize: 36, lineHeight: 1.25, boxShadow: "0 18px 40px rgba(0,0,0,0.45)" }}>{children}</div>
    </div>
  );
  return (
    <div style={{ position: "absolute", left: 60, right: 60, top: it.y ?? 1180, opacity: o }}>
      <div style={{ fontFamily: SANS, fontSize: 24, letterSpacing: 4, color: "rgba(255,255,255,0.85)" }}>TU CLIENTE PREGUNTA…</div>
      <B p={sp(f, fps, it.at, 12)}>{it.q}</B>
      {typing ? <B me p={1}><span style={{ letterSpacing: 6 }}>{"•••".slice(0, 1 + (Math.floor(f / 6) % 3))}</span></B> : null}
      {r > 0 ? <B me p={r}>{it.r}</B> : null}
    </div>
  );
};

const Tachado: React.FC<{ it: Item }> = ({ it }) => {
  const { f, fps, t } = useT();
  const o = life(f, fps, it.at, it.until);
  const g = t >= it.goodAt ? sp(f, fps, it.goodAt, 13) : 0;
  return (
    <AbsoluteFill style={{ opacity: o }}>
      <div style={{ position: "absolute", top: 640, width: "100%", textAlign: "center" }}>
        <div style={{ position: "relative", display: "inline-block" }}>
          <span style={{ fontFamily: ANTON, fontSize: 150, lineHeight: 1, color: CREAM, opacity: g > 0 ? 0.55 : 1 }}>{it.bad}</span>
          <Trazo d="M-10 95 C 260 60, 560 120, 860 70" at={it.strikeAt} dur={0.35} w={860} h={160} width={20} style={{ left: 0, top: 0 }} />
        </div>
      </div>
      {g > 0 ? (
        <div style={{ position: "absolute", top: 960, width: "100%", textAlign: "center", opacity: g, transform: `translateY(${(1 - g) * 40}px)` }}>
          <div style={{ fontFamily: SANS, fontSize: 28, letterSpacing: 8, color: "rgba(255,255,255,0.8)" }}>ES UN</div>
          <div style={{ fontFamily: SERIF, fontStyle: "italic", fontSize: 140, lineHeight: 1.05, backgroundImage: GOLD_GRAD, WebkitBackgroundClip: "text", color: "transparent" }}>{it.good}</div>
          <Trazo d="M260 10 C 450 30, 650 30, 820 6" at={it.goodAt + 0.3} w={1080} h={40} color={GOLD2} width={8} style={{ left: 0 }} />
        </div>
      ) : null}
    </AbsoluteFill>
  );
};

const Proximo: React.FC<{ it: Item }> = ({ it }) => {
  const { f, fps, t } = useT();
  const o = life(f, fps, it.at, it.until);
  const bell = Math.sin((t - it.at) * 14) * Math.max(0, 1 - (t - it.at) * 0.8) * 16;
  return (
    <div style={{ position: "absolute", top: it.y ?? 1330, width: "100%", display: "flex", justifyContent: "center", opacity: o, transform: `translateY(${(1 - o) * 80}px)` }}>
      <Papel rot={-2} style={{ width: 820, display: "flex", gap: 26, alignItems: "center" }}>
        <div style={{ fontSize: 80, transform: `rotate(${bell}deg)` }}>🔔</div>
        <div>
          <div style={{ fontFamily: SANS, fontSize: 24, letterSpacing: 6, color: "#8a6a14" }}>{it.kicker}</div>
          <div style={{ fontFamily: SERIF, fontStyle: "italic", fontSize: 54, lineHeight: 1.08, marginTop: 6 }}>{it.text}</div>
        </div>
      </Papel>
    </div>
  );
};

const Cierre: React.FC<{ it: Item }> = ({ it }) => {
  const { f, fps, t } = useT();
  const a = sp(f, fps, it.at + 0.4, 15);
  const b = t >= it.at + 1.0 ? sp(f, fps, it.at + 1.0, 10) : 0;
  const c = t >= it.at + 1.5 ? sp(f, fps, it.at + 1.5, 12) : 0;
  const tap = t > it.at + 2.2 ? 1 - 0.06 * Math.max(0, Math.sin((t - it.at - 2.2) * 7)) : 1;
  return (
    <AbsoluteFill>
      <div style={{ position: "absolute", top: 250, width: "100%", textAlign: "center", opacity: a, transform: `translateY(${(1 - a) * -30}px)` }}>
        <div style={{ fontFamily: SANS, fontSize: 28, letterSpacing: 9, color: GOLD2 }}>ESPECIALISTAS EN PLATA .925</div>
        <div style={{ fontFamily: SERIF, fontStyle: "italic", fontSize: 64, color: "#fff", marginTop: 8, textShadow: "0 6px 24px rgba(0,0,0,0.8)" }}>al mayoreo</div>
      </div>
      <div style={{ position: "absolute", top: 1430, width: "100%", textAlign: "center", opacity: a }}>
        <div style={{ fontFamily: ANTON, fontSize: 104, color: CREAM, letterSpacing: 2, textShadow: "0 8px 30px rgba(0,0,0,0.8)" }}>{it.web}</div>
        <div style={{ marginTop: 22, display: "inline-block", padding: "22px 76px", borderRadius: 60, background: GOLD_GRAD, color: INK, fontFamily: SANSX, fontSize: 52,
          transform: `scale(${b * tap})`, boxShadow: "0 0 40px rgba(243,217,122,0.55)" }}>SÍGUENOS ＋</div>
        <div style={{ marginTop: 26, fontFamily: SANS, fontSize: 32, color: "#fff", opacity: c, textShadow: "0 4px 14px rgba(0,0,0,0.8)" }}>↗ {it.share}</div>
      </div>
    </AbsoluteFill>
  );
};

// ───────────── v3: consejos y datos de los guiones 2 y 3 ─────────────
const Consejo: React.FC<{ it: Item }> = ({ it }) => {
  const { f, fps, t } = useT();
  const o = life(f, fps, it.at, it.until);
  const m = t >= it.markAt ? sp(f, fps, it.markAt, 10) : 0;
  const x = it.mark === "x";
  return (
    <div style={{ position: "absolute", top: it.y ?? 1400, left: 60, right: 60, opacity: o, transform: `translateY(${(1 - o) * 120}px) rotate(${(1 - o) * -4}deg)` }}>
      <Papel rot={-1.5} style={{ padding: "26px 34px 26px 200px", minHeight: 170 }}>
        <div style={{ position: "absolute", left: 28, top: 8, fontFamily: ANTON, fontSize: 150, lineHeight: 1, backgroundImage: GOLD_GRAD, WebkitBackgroundClip: "text", color: "transparent", padding: "0 6px 10px" }}>{String(it.n).padStart(2, "0")}</div>
        <div style={{ fontFamily: SANS, fontSize: 22, letterSpacing: 5, color: "#8a6a14" }}>CONSEJO {it.n} DE {it.total}</div>
        <div style={{ fontFamily: SERIF, fontStyle: "italic", fontSize: 50, lineHeight: 1.08, marginTop: 6, paddingRight: 80 }}>{it.title}</div>
        <div style={{ display: "flex", gap: 10, marginTop: 14 }}>
          {Array.from({ length: it.total }).map((_, k) => <div key={k} style={{ width: 34, height: 6, borderRadius: 3, background: k < it.n ? GOLD : "rgba(20,18,16,0.15)" }} />)}
        </div>
        {m > 0 ? (
          <div style={{ position: "absolute", right: 26, top: 30, width: 96, height: 96, borderRadius: 48, border: `6px solid ${x ? RED : "#2f7d4f"}`, transform: `scale(${interpolate(m, [0, 1], [1.8, 1])}) rotate(-8deg)`, opacity: Math.min(1, m * 2), display: "flex", alignItems: "center", justifyContent: "center" }}>
            <span style={{ fontFamily: ANTON, fontSize: 64, color: x ? RED : "#2f7d4f", lineHeight: 1 }}>{x ? "✕" : "✓"}</span>
          </div>
        ) : null}
      </Papel>
    </div>
  );
};

const Composicion: React.FC<{ it: Item }> = ({ it }) => {
  const { f, fps, t } = useT();
  const o = life(f, fps, it.at, it.until);
  const fa = interpolate(t, [it.aAt, it.aAt + 0.8], [0, 92.5], clamp), fb = interpolate(t, [it.bAt, it.bAt + 0.6], [0, 7.5], clamp);
  const cu = t >= it.cuAt ? sp(f, fps, it.cuAt, 10) : 0;
  const Fila: React.FC<{ v: number; label: string; color: string; show: boolean }> = ({ v, label, color, show }) => (
    <div style={{ opacity: show ? 1 : 0.25, marginTop: 14 }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline" }}>
        <span style={{ fontFamily: ANTON, fontSize: 84, lineHeight: 1 }}>{v.toFixed(1)} %</span>
        <span style={{ fontFamily: SERIF, fontStyle: "italic", fontSize: 44 }}>{label}</span>
      </div>
      <div style={{ height: 16, background: "rgba(20,18,16,0.12)", borderRadius: 8, marginTop: 8 }}><div style={{ height: 16, width: `${v}%`, background: color, borderRadius: 8 }} /></div>
    </div>
  );
  return (
    <div style={{ position: "absolute", top: it.y ?? 1180, left: 90, right: 90, opacity: o, transform: `translateY(${(1 - o) * 100}px)` }}>
      <Papel rot={1.2} style={{ padding: "24px 36px 30px" }}>
        <div style={{ fontFamily: SANS, fontSize: 22, letterSpacing: 5, color: "#8a6a14" }}>COMPOSICIÓN DE LA PLATA .925</div>
        <Fila v={fa} label="plata pura" color={GOLD_GRAD} show={t >= it.aAt} />
        <Fila v={fb} label="cobre" color="linear-gradient(90deg,#b8653a,#d9895a)" show={t >= it.bAt} />
        {cu > 0 ? <div style={{ position: "absolute", right: -26, top: -30, width: 110, height: 110, borderRadius: 14, background: "#b8653a", color: CREAM, transform: `rotate(10deg) scale(${interpolate(cu, [0, 1], [1.6, 1])})`, display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", boxShadow: "0 14px 24px rgba(0,0,0,0.4)" }}>
          <span style={{ fontFamily: ANTON, fontSize: 56, lineHeight: 1 }}>Cu</span><span style={{ fontFamily: SANS, fontSize: 18 }}>cobre</span></div> : null}
      </Papel>
    </div>
  );
};

const Dureza: React.FC<{ it: Item }> = ({ it }) => {
  const { f, fps, t } = useT();
  const o = life(f, fps, it.at, it.until);
  const a = t >= it.softAt ? sp(f, fps, it.softAt, 12) : 0, b = t >= it.resAt ? sp(f, fps, it.resAt, 12) : 0;
  const Col: React.FC<{ k: number; top: string; big: string; txt: string; good: boolean }> = ({ k, top, big, txt, good }) => (
    <div style={{ flex: 1, opacity: 0.2 + 0.8 * k, transform: `translateY(${(1 - k) * 40}px)`, textAlign: "center" }}>
      <div style={{ fontFamily: SANS, fontSize: 22, letterSpacing: 4, color: "#8a6a14" }}>{top}</div>
      <div style={{ fontFamily: ANTON, fontSize: 92, lineHeight: 1.05, color: good ? INK : "#7d756b" }}>{big}</div>
      <div style={{ fontFamily: SERIF, fontStyle: "italic", fontSize: 40, color: good ? "#2f7d4f" : RED }}>{txt}</div>
    </div>
  );
  return (
    <div style={{ position: "absolute", top: it.y ?? 1250, left: 70, right: 70, opacity: o, transform: `translateY(${(1 - o) * 100}px)` }}>
      <Papel rot={-1} style={{ display: "flex", gap: 20, padding: "26px 20px" }}>
        <Col k={a} top="PLATA 100 %" big="BLANDA" txt="se raya y deforma" good={false} />
        <div style={{ width: 2, background: "rgba(20,18,16,0.2)" }} />
        <Col k={b} top="PLATA .925" big="RESISTE" txt="dura mucho más" good />
      </Papel>
    </div>
  );
};

const Usos: React.FC<{ it: Item }> = ({ it }) => {
  const { f, fps, t } = useT();
  const o = life(f, fps, it.at, it.until);
  return (
    <div style={{ position: "absolute", top: it.y ?? 1180, left: 0, right: 0, display: "flex", flexWrap: "wrap", justifyContent: "center", gap: 18, padding: "0 70px", opacity: o }}>
      {(it.list as { label: string; at: number }[]).map((u, k) => {
        const e = t >= u.at ? sp(f, fps, u.at, 11) : 0;
        return (
          <div key={k} style={{ transform: `translateY(${(1 - e) * 80}px) rotate(${(k % 2 ? 2 : -2) + (1 - e) * 10}deg) scale(${0.6 + 0.4 * e})`, opacity: e }}>
            <Papel rot={0} tape={false} style={{ padding: "12px 30px" }}><span style={{ fontFamily: ANTON, fontSize: 64, letterSpacing: 1 }}>{u.label.toUpperCase()}</span></Papel>
          </div>
        );
      })}
    </div>
  );
};

const ITEMS: Record<string, React.FC<{ it: Item }>> = {
  consejo: Consejo, composicion: Composicion, dureza: Dureza, usos: Usos,
  sello: Sello, encuesta: Encuesta, titulo: Titulo, formula: Formula, particulas: Particulas, nota: Nota, flecha: Flecha,
  comparar: Comparar, sello925: Sello925, chat: Chat, tachado: Tachado, proximo: Proximo, cierre: Cierre,
};

export const PacoPlata3: React.FC<Paco3Props> = (p) => {
  const { t } = useT();
  const cierre = p.items.find((x) => x.type === "cierre");
  const showSubs = !cierre || t < cierre.at;
  return (
    <AbsoluteFill style={{ background: INK }}>
      <Escenas scenes={p.scenes} />
      <Atmosfera />
      {p.items.map((it, i) => {
        const C = ITEMS[it.type];
        return it.type in ITEMS && t >= it.at - 0.05 && t < it.until + 0.05 ? <C key={i} it={it} /> : null;
      })}
      {p.chapters.map((c, i) => (t >= c.at - 0.05 && t < c.until + 0.05 ? <Capitulo key={i} c={c} /> : null))}
      {showSubs ? <Subtitulos words={p.words} keys={p.keywords} capY={p.capY} /> : null}
      {p.scenes.slice(1).map((s, i) => <Destello key={i} at={s.at} />)}
      <Grano />
      <Marca duration={p.duration} episode={p.episode} />
    </AbsoluteFill>
  );
};
