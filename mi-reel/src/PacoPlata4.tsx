// Paco 925 v4 — "que no se note IA": madera real, piezas reales del catálogo (joyeriapaco.com) con sombra,
// foto real del cliente (antes/después), subtítulos sencillos y UN solo dato por escena. Sin 3D ni efectos llamativos.
import React from "react";
import {
  AbsoluteFill, Audio, CalculateMetadataFunction, Img, continueRender, delayRender, interpolate,
  spring, staticFile, useCurrentFrame, useVideoConfig, Easing,
} from "remotion";

declare global { interface Window { __paco4Fonts?: boolean } }
if (typeof window !== "undefined" && !window.__paco4Fonts) {
  window.__paco4Fonts = true;
  const h = delayRender("fuentes Paco v4");
  Promise.all([
    new FontFace("P4Sans", `url(${staticFile("paco/fonts/montserrat.woff2")})`, { weight: "100 900" }),
    new FontFace("P4Serif", `url(${staticFile("paco/fonts/playfair-700-normal.woff2")})`, { weight: "700" }),
  ].map((f) => f.load().then((x) => document.fonts.add(x))))
    .then(() => continueRender(h)).catch(() => continueRender(h));
}
const SANS = "P4Sans, Arial, sans-serif";
const SERIF = "P4Serif, Georgia, serif";
const GOLD = "#e2bf5a";
const INK = "#1d1712";
const CREAM = "#fbf6ec";
const XF = 0.35; // fundido entre escenas (s)

type Word = { w: string; s: number; e: number; sent: number };
type Pieza = { src: string; at?: number; w?: number; x?: number; y?: number; rot?: number };
type Cambio = { t: number; texto: string };
type Dato = { texto: string; at: number; cambia?: Cambio[]; grande?: boolean };
type Escena = {
  s: number; e: number; tipo: "pieza" | "foto" | "cierre";
  piezas?: Pieza[]; foto?: string; foco?: "antes" | "despues" | "ambos" | "barrido"; dato?: Dato;
};
export type Paco4Props = { voz: string; duration: number; words: Word[]; scenes: Escena[]; keywords: string[]; logo: string; madera: string };

export const calcPaco4: CalculateMetadataFunction<Paco4Props> = ({ props }) => ({ durationInFrames: Math.ceil(props.duration * 30) });

const useT = () => { const f = useCurrentFrame(); const { fps } = useVideoConfig(); return { f, fps, t: f / fps }; };
const sp = (f: number, fps: number, at: number, damping = 18) => spring({ frame: f - at * fps, fps, config: { damping, mass: 0.8 } });

// ---------- fondo: mesa de madera con luz de ventana y leve "cámara en mano" ----------
const Mesa: React.FC<{ src: string }> = ({ src }) => {
  const { t } = useT();
  return (
    <AbsoluteFill>
      <Img src={staticFile(src)} style={{
        position: "absolute", width: "130%", height: "130%", left: "-15%", top: "-15%", objectFit: "cover",
        transform: `translate(${Math.sin(t * 0.13) * 18}px, ${Math.cos(t * 0.11) * 22}px) rotate(${Math.sin(t * 0.07) * 0.6}deg)`,
        filter: "saturate(0.92) brightness(1.02)",
      }} />
      <AbsoluteFill style={{ background: "radial-gradient(ellipse 90% 60% at 30% 20%, rgba(255,246,225,0.35), rgba(255,246,225,0) 70%)" }} />
      <AbsoluteFill style={{ background: "radial-gradient(ellipse 85% 75% at 50% 45%, rgba(0,0,0,0) 55%, rgba(20,12,4,0.55) 100%)" }} />
    </AbsoluteFill>
  );
};

// ---------- pieza del catálogo con sombra suave ----------
const PiezaImg: React.FC<{ p: Pieza; s: number; e: number; n: number; i: number }> = ({ p, s, e, n, i }) => {
  const { f, fps, t } = useT();
  const at = p.at ?? s;
  const k = sp(f, fps, at, 22);
  const lay = n === 1 ? { x: 0.5, y: 0.455, w: 0.7 } : n === 2 ? { x: [0.3, 0.7][i], y: 0.45, w: 0.42 }
    : n === 3 ? { x: [0.24, 0.76, 0.5][i], y: [0.36, 0.36, 0.56][i], w: 0.4 } : { x: [0.27, 0.73, 0.27, 0.73][i % 4], y: [0.34, 0.34, 0.56, 0.56][i % 4], w: 0.38 };
  const x = p.x ?? lay.x, y = p.y ?? lay.y, w = (p.w ?? lay.w) * 1080;
  const kb = interpolate(t, [s, e + XF], [1, 1.06]);
  return (
    <div style={{
      position: "absolute", left: x * 1080 - w / 2, top: y * 1920 - w / 2, width: w, height: w,
      display: "flex", alignItems: "center", justifyContent: "center", opacity: k,
      transform: `translateY(${(1 - k) * 40}px) scale(${(0.95 + 0.05 * k) * kb}) rotate(${p.rot ?? 0}deg)`,
    }}>
      <Img src={staticFile(p.src)} style={{
        maxWidth: "100%", maxHeight: "100%", objectFit: "contain",
        filter: "drop-shadow(0 26px 22px rgba(30,16,4,0.45)) drop-shadow(0 4px 4px rgba(30,16,4,0.35))",
      }} />
    </div>
  );
};

// ---------- foto real del cliente (impresa sobre la mesa) ----------
const Foto: React.FC<{ src: string; foco: Escena["foco"]; s: number; e: number }> = ({ src, foco, s, e }) => {
  const { f, fps, t } = useT();
  const k = sp(f, fps, s, 20);
  const kb = interpolate(t, [s, e + XF], [1, 1.05]);
  // la foto del cliente es vertical con dos mitades (arriba "antes", abajo "después")
  const W = foco === "ambos" ? 720 : 860;
  const H = foco === "ambos" ? 1282 : 765;
  let pos = foco === "despues" ? 100 : 0;
  if (foco === "barrido") pos = interpolate(t, [s + 0.6, s + 2.2], [0, 100], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: Easing.inOut(Easing.cubic) });
  return (
    <div style={{
      position: "absolute", left: 540 - W / 2 - 22, top: (foco === "ambos" ? 860 : 820) - H / 2 - 22, padding: 22, background: CREAM,
      borderRadius: 6, boxShadow: "0 30px 50px rgba(25,12,2,0.5)", opacity: k,
      transform: `rotate(${foco === "ambos" ? -1.5 : 1.2}deg) translateY(${(1 - k) * 50}px) scale(${kb})`,
    }}>
      <div style={{ width: W, height: H, backgroundImage: `url(${staticFile(src)})`, backgroundSize: foco === "ambos" ? "cover" : "100% 200%",
        backgroundPosition: foco === "ambos" ? "center" : `center ${pos}%` }} />
    </div>
  );
};

// ---------- un dato por escena ----------
const DatoCard: React.FC<{ d: Dato; e: number }> = ({ d, e }) => {
  const { f, fps, t } = useT();
  if (t < d.at) return null;
  let texto = d.texto;
  let cambio = d.at;
  for (const c of d.cambia ?? []) if (t >= c.t) { texto = c.texto; cambio = c.t; }
  const k = sp(f, fps, d.at, 20);
  const kc = d.cambia ? sp(f, fps, cambio, 16) : 1;
  const out = interpolate(t, [e - 0.1, e + XF - 0.05], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  return (
    <div style={{ position: "absolute", top: 250, width: "100%", display: "flex", justifyContent: "center", opacity: k * out }}>
      <div style={{
        background: "rgba(251,246,236,0.94)", color: INK, borderRadius: 22, padding: d.grande ? "22px 54px" : "20px 44px",
        fontFamily: d.grande ? SERIF : SANS, fontWeight: 700, fontSize: d.grande ? 92 : 58, letterSpacing: d.grande ? 1 : -0.5,
        boxShadow: "0 14px 30px rgba(25,12,2,0.35)", transform: `translateY(${(1 - k) * -24}px) scale(${0.96 + 0.04 * kc})`,
        borderBottom: `5px solid ${GOLD}`, maxWidth: 920, textAlign: "center", lineHeight: 1.15,
      }}>{texto}</div>
    </div>
  );
};

// ---------- subtítulos: páginas cortas, palabra activa en blanco, clave en dorado ----------
const limpia = (w: string) => w.replace(/[.,…:;]+$/u, "").replace(/…/gu, "");
const paginas = (words: Word[]) => {
  const out: Word[][] = []; let cur: Word[] = [];
  words.forEach((w, i) => {
    cur.push(w);
    const nx = words[i + 1];
    const corte = /[.?!…,:]$/u.test(w.w) || !nx || nx.sent !== w.sent || cur.length >= 4 || (nx && nx.s - w.e > 0.35);
    if (corte) { out.push(cur); cur = []; }
  });
  return out;
};
const Subs: React.FC<{ words: Word[]; keywords: string[] }> = ({ words, keywords }) => {
  const { t } = useT();
  const pags = React.useMemo(() => paginas(words), [words]);
  const pg = pags.find((p, i) => t >= p[0].s - 0.08 && t < (pags[i + 1]?.[0].s ?? p[p.length - 1].e + 0.6) - 0.08 && t < p[p.length - 1].e + 0.6);
  if (!pg) return null;
  const k = interpolate(t, [pg[0].s - 0.08, pg[0].s + 0.08], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const kw = keywords.map((x) => x.toLowerCase());
  return (
    <div style={{ position: "absolute", top: 1330, width: "100%", display: "flex", justifyContent: "center", opacity: k }}>
      <div style={{ maxWidth: 940, textAlign: "center", fontFamily: SANS, fontWeight: 800, fontSize: 76, lineHeight: 1.12, letterSpacing: -1 }}>
        {pg.map((w, i) => {
          const on = t >= w.s - 0.05;
          const clave = kw.some((x) => limpia(w.w).toLowerCase().replace(/[¿?¡!]/gu, "") === x);
          return (
            <span key={i} style={{
              color: clave ? GOLD : "#fff", opacity: on ? 1 : 0.55,
              textShadow: "0 3px 12px rgba(0,0,0,0.75), 0 1px 2px rgba(0,0,0,0.9)",
            }}>{limpia(w.w)}{i < pg.length - 1 ? " " : ""}</span>
          );
        })}
      </div>
    </div>
  );
};

// ---------- cierre de marca ----------
const Cierre: React.FC<{ sc: Escena; logo: string }> = ({ sc, logo }) => {
  const { f, fps } = useT();
  const a = sp(f, fps, sc.s, 20), b = sp(f, fps, sc.s + 0.5, 20), c = sp(f, fps, sc.s + 0.9, 20);
  return (
    <AbsoluteFill>
      {(sc.piezas ?? []).map((p, i) => (
        <PiezaImg key={i} p={{ ...p, at: sc.s + 0.2 + i * 0.15, w: 0.25, x: [0.2, 0.5, 0.8][i % 3], y: 0.6 }} s={sc.s} e={sc.e} n={3} i={i} />
      ))}
      <div style={{ position: "absolute", top: 240, width: "100%", display: "flex", flexDirection: "column", alignItems: "center", gap: 34 }}>
        <div style={{ background: "#fff", borderRadius: 26, padding: "26px 40px", boxShadow: "0 20px 40px rgba(25,12,2,0.4)", opacity: a, transform: `scale(${0.92 + 0.08 * a})` }}>
          <Img src={staticFile(logo)} style={{ width: 440, display: "block" }} />
        </div>
        <div style={{ fontFamily: SANS, fontWeight: 700, fontSize: 60, color: "#fff", textShadow: "0 3px 12px rgba(0,0,0,0.7)", opacity: b, transform: `translateY(${(1 - b) * 20}px)` }}>joyeriapaco.com</div>
        <div style={{ fontFamily: SANS, fontWeight: 800, fontSize: 46, color: INK, background: GOLD, borderRadius: 60, padding: "14px 46px", opacity: c, transform: `scale(${0.9 + 0.1 * c})` }}>SÍGUENOS</div>
      </div>
    </AbsoluteFill>
  );
};

const LogoMini: React.FC<{ logo: string; fin: number }> = ({ logo, fin }) => {
  const { t } = useT();
  const o = interpolate(t, [0.4, 1.0, fin - 0.4, fin], [0, 1, 1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  return (
    <div style={{ position: "absolute", top: 70, left: 60, background: "rgba(255,255,255,0.92)", borderRadius: 14, padding: "10px 16px", opacity: o * 0.95 }}>
      <Img src={staticFile(logo)} style={{ width: 170, display: "block" }} />
    </div>
  );
};

const EscenaV: React.FC<{ sc: Escena; logo: string }> = ({ sc, logo }) => {
  const { t } = useT();
  if (t < sc.s - 0.01 || t > sc.e + XF) return null;
  const o = interpolate(t, [sc.s, sc.s + XF, sc.e, sc.e + XF], [0, 1, 1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const n = sc.piezas?.length ?? 0;
  return (
    <AbsoluteFill style={{ opacity: sc.s < 0.05 ? Math.min(1, o + (t < XF ? 1 : 0)) : o }}>
      {sc.tipo === "foto" && sc.foto && <Foto src={sc.foto} foco={sc.foco} s={sc.s} e={sc.e} />}
      {sc.tipo === "pieza" && (sc.piezas ?? []).map((p, i) => <PiezaImg key={i} p={p} s={sc.s} e={sc.e} n={n} i={i} />)}
      {sc.tipo === "cierre" && <Cierre sc={sc} logo={logo} />}
      {sc.dato && <DatoCard d={sc.dato} e={sc.e} />}
    </AbsoluteFill>
  );
};

export const PacoPlata4: React.FC<Paco4Props> = (p) => {
  const fin = p.scenes.find((s) => s.tipo === "cierre")?.s ?? p.duration;
  return (
    <AbsoluteFill style={{ background: "#3a2a1a" }}>
      <Mesa src={p.madera} />
      {p.scenes.map((sc, i) => <EscenaV key={i} sc={sc} logo={p.logo} />)}
      <Subs words={p.words} keywords={p.keywords} />
      <LogoMini logo={p.logo} fin={fin} />
      {p.voz ? <Audio src={staticFile(p.voz)} /> : null}
    </AbsoluteFill>
  );
};
