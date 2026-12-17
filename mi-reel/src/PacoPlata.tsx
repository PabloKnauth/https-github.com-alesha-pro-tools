// Joyería Paco Plata — serie "El mundo de la plata": piezas 3D de Blender (secuencias PNG con alfa,
// sfx/paco_blender.py) + motion graphics. Escenas y tiempos los arma sfx/paco_specs.py desde la voz.
import React from "react";
import {
  AbsoluteFill,
  Audio,
  CalculateMetadataFunction,
  Img,
  Sequence,
  continueRender,
  delayRender,
  interpolate,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";

const SANS = "PacoSans, Montserrat, sans-serif";
const SERIF = "PacoSerif, Georgia, serif";
const GOLD = "#d4af37";
const GOLD2 = "#f3d97a";
const INK = "#0b0b0d";
const SILVER = "linear-gradient(180deg,#ffffff 0%,#d7d9de 38%,#9fa3ab 62%,#eceef2 100%)";

declare global {
  interface Window {
    __pacoFonts?: boolean;
  }
}
if (typeof window !== "undefined" && !window.__pacoFonts) {
  window.__pacoFonts = true;
  const h = delayRender("fuentes Paco");
  Promise.all([
    new FontFace("PacoSans", `url(${staticFile("paco/fonts/montserrat.woff2")})`, { weight: "100 900" }),
    new FontFace("PacoSerif", `url(${staticFile("paco/fonts/cinzel-700.woff2")})`, { weight: "700" }),
  ].map((f) => f.load().then((x) => document.fonts.add(x))))
    .then(() => continueRender(h))
    .catch(() => continueRender(h));
}

export type W = { w: string; s: number; e: number; sent: number };
export type Key = [number, number]; // [segundo, valor]
export type Hero = { kind: "cadena" | "anillo"; at: number; until: number; tarnish?: Key[]; scale?: number; y?: number; frames?: number };
export type Widget =
  | { type: "particulas"; at: number; until: number; label?: string }
  | { type: "iconos"; at: number; until: number; items: { icon: string; label: string; at: number }[] }
  | { type: "sello"; at: number; until: number; text: string; tachar?: number; color?: string }
  | { type: "moneda"; at: number; until: number; text: string }
  | { type: "barra"; at: number; until: number; a: number; b?: number; la: string; lb?: string; bAt?: number }
  | { type: "doblar"; at: number; until: number; strongAt: number }
  | { type: "productos"; at: number; until: number; items: { img: string; label: string; at: number }[] }
  | { type: "numero"; at: number; until: number; n: string; text: string }
  | { type: "consejo"; at: number; until: number; n: number; icon: string; good: string; bad?: string; x?: boolean }
  | { type: "cierre"; at: number; until: number; web?: string; follow?: string };
export type Chapter = { at: number; until: number; n?: string; label: string };
export type Tag = { at: number; until: number; text: string; tone?: "oro" | "rojo" | "plata" };
export type Sfx = { t: number; src: string; vol?: number };
export type PacoProps = {
  voz: string;
  duration: number;
  words: W[];
  keywords?: string[];
  heroes: Hero[];
  widgets: Widget[];
  chapters: Chapter[];
  tags: Tag[];
  glints?: number[];
  sfx?: Sfx[];
  meter?: { at: number; until: number };
};

export const calcPaco: CalculateMetadataFunction<PacoProps> = ({ props }) => ({
  durationInFrames: Math.max(30, Math.ceil(props.duration * 30)),
});

const keyAt = (k: Key[] | undefined, t: number, def = 0) => {
  if (!k || !k.length) return def;
  if (t <= k[0][0]) return k[0][1];
  for (let i = 1; i < k.length; i++) {
    if (t <= k[i][0]) {
      const [t0, v0] = k[i - 1];
      const [t1, v1] = k[i];
      const u = (t - t0) / Math.max(1e-3, t1 - t0);
      const e = u * u * (3 - 2 * u);
      return v0 + (v1 - v0) * e;
    }
  }
  return k[k.length - 1][1];
};

const useT = () => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  return { f, t: f / fps, fps };
};

const pop = (f: number, fps: number, at: number, until?: number) => {
  const a = spring({ frame: f - at * fps, fps, config: { damping: 13, mass: 0.6 } });
  const out = until === undefined ? 1 : interpolate(f, [until * fps - 8, until * fps], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  return Math.min(a, out);
};

// ── Fondo de estudio: negro con bokeh plateado, piso reflejante y destellos.
const Fondo: React.FC = () => {
  const { f } = useT();
  const B = [
    [0.15, 0.1, 150], [0.85, 0.14, 200], [0.6, 0.28, 120], [0.1, 0.42, 210], [0.92, 0.48, 140],
    [0.42, 0.05, 110], [0.75, 0.62, 240], [0.22, 0.66, 130], [0.5, 0.45, 280],
  ];
  return (
    <AbsoluteFill style={{ background: "radial-gradient(ellipse 85% 55% at 50% 42%, #2b2c31 0%, #141417 55%, #070708 100%)" }}>
      {B.map(([x, y, r], i) => (
        <div key={i} style={{ position: "absolute", left: x * 1080 - r + Math.sin(f / 95 + i) * 16, top: y * 1920 - r + Math.cos(f / 120 + i * 1.6) * 12,
          width: r * 2, height: r * 2, borderRadius: "50%", filter: "blur(4px)",
          opacity: interpolate(Math.sin(f / 75 + i * 2.2), [-1, 1], [0.35, 0.8]),
          background: "radial-gradient(circle, rgba(225,228,236,0.11) 0%, rgba(225,228,236,0.09) 55%, transparent 72%)" }} />
      ))}
      <div style={{ position: "absolute", left: 0, right: 0, top: 1240, bottom: 0,
        background: "linear-gradient(180deg, rgba(255,255,255,0.07) 0%, rgba(20,20,23,0.0) 6%, #0c0c0e 40%, #060607 100%)",
        borderTop: "2px solid rgba(255,255,255,0.14)" }} />
    </AbsoluteFill>
  );
};

// ── Pieza 3D: secuencia PNG en bucle; "negra" encima con opacidad = oxidación (misma pieza, misma cámara).
const Pieza: React.FC<{ h: Hero }> = ({ h }) => {
  const { f, t, fps } = useT();
  const n = h.frames ?? 150;
  const idx = Math.floor(f % n);
  const name = (e: string) => staticFile(`paco/3d/${h.kind}_${e}/${String(idx).padStart(4, "0")}.png`);
  const tar = keyAt(h.tarnish, t, 0);
  const ent = pop(f, fps, h.at, h.until);
  const size = 1080 * (h.scale ?? 1);
  const y = h.y ?? 330;
  const float = Math.sin(f / 40) * 10;
  return (
    <div style={{ position: "absolute", left: (1080 - size) / 2, top: y + float, width: size, height: size,
      transform: `scale(${0.86 + 0.14 * ent})`, opacity: ent }}>
      <div style={{ position: "absolute", left: "18%", right: "18%", top: "86%", height: 70, borderRadius: "50%",
        background: "radial-gradient(ellipse, rgba(0,0,0,0.55), transparent 70%)", filter: "blur(10px)" }} />
      <Img src={name("limpia")} style={{ position: "absolute", width: "100%", height: "100%" }} />
      {h.tarnish && tar > 0.003 ? <Img src={name("negra")} style={{ position: "absolute", width: "100%", height: "100%", opacity: tar }} /> : null}
    </div>
  );
};

// ── Medidor de brillo (lado izquierdo), lee la oxidación de la pieza activa.
const Medidor: React.FC<{ heroes: Hero[]; at: number; until: number }> = ({ heroes, at, until }) => {
  const { f, t, fps } = useT();
  const h = heroes.find((x) => t >= x.at && t < x.until && x.tarnish);
  const v = h ? 1 - keyAt(h.tarnish, t, 0) : 1;
  const o = pop(f, fps, at, until);
  const col = v > 0.6 ? "linear-gradient(180deg,#ffffff,#c9ccd3)" : v > 0.3 ? `linear-gradient(180deg,${GOLD2},${GOLD})` : "linear-gradient(180deg,#ff8a7a,#d8392b)";
  return (
    <div style={{ position: "absolute", left: 70, top: 560, width: 70, opacity: o, fontFamily: SANS, color: "#fff", textAlign: "center" }}>
      <div style={{ fontWeight: 800, fontSize: 22, letterSpacing: 3, marginBottom: 12 }}>BRILLO</div>
      <div style={{ margin: "0 auto", width: 30, height: 380, borderRadius: 16, background: "rgba(255,255,255,0.08)", border: "2px solid rgba(255,255,255,0.35)", position: "relative", overflow: "hidden" }}>
        <div style={{ position: "absolute", left: 3, right: 3, bottom: 3, height: `${Math.max(4, v * 100 - 2)}%`, borderRadius: 12, background: col, boxShadow: "0 0 18px rgba(255,255,255,0.35)" }} />
      </div>
      <div style={{ fontWeight: 900, fontSize: 30, marginTop: 12 }}>{Math.round(v * 100)}%</div>
    </div>
  );
};

// ── Capítulo: píldora negra con borde dorado y número en círculo dorado.
const Capitulo: React.FC<{ c: Chapter }> = ({ c }) => {
  const { f, fps } = useT();
  const o = pop(f, fps, c.at, c.until);
  return (
    <div style={{ position: "absolute", top: 420, left: 0, right: 0, display: "flex", justifyContent: "center", opacity: o, transform: `translateY(${(1 - o) * -30}px)` }}>
      <div style={{ display: "flex", alignItems: "center", gap: 18, padding: "14px 34px 14px 16px", borderRadius: 60, background: "rgba(10,10,12,0.78)",
        border: `3px solid ${GOLD}`, boxShadow: "0 10px 40px rgba(0,0,0,0.5), inset 0 0 20px rgba(212,175,55,0.12)", fontFamily: SANS }}>
        {c.n ? (
          <div style={{ width: 62, height: 62, borderRadius: "50%", background: `linear-gradient(160deg, ${GOLD2}, ${GOLD})`, color: INK, fontWeight: 900, fontSize: 36,
            display: "flex", alignItems: "center", justifyContent: "center" }}>{c.n}</div>
        ) : null}
        <div style={{ color: "#fff", fontWeight: 850, fontSize: 44, letterSpacing: 1.5 }}>{c.label}</div>
      </div>
    </div>
  );
};

// ── Etiqueta inferior.
const Etiqueta: React.FC<{ g: Tag; i: number }> = ({ g, i }) => {
  const { f, fps } = useT();
  const o = pop(f, fps, g.at, g.until);
  const bg = g.tone === "rojo" ? "linear-gradient(180deg,#ff5b4a,#c3271a)" : g.tone === "plata" ? SILVER : `linear-gradient(180deg, ${GOLD2}, ${GOLD})`;
  const fg = g.tone === "rojo" ? "#fff" : INK;
  return (
    <div style={{ position: "absolute", top: 1500 + i * 92, left: 0, right: 0, display: "flex", justifyContent: "center", opacity: o, transform: `scale(${0.7 + 0.3 * o})` }}>
      <div style={{ padding: "16px 40px", borderRadius: 50, background: bg, color: fg, fontFamily: SANS, fontWeight: 900, fontSize: 44, letterSpacing: 1, boxShadow: "0 12px 30px rgba(0,0,0,0.45)" }}>{g.text}</div>
    </div>
  );
};

// ── Subtítulos arriba: frase corta, palabra activa en blanco grueso; claves en dorado.
const Subtitulos: React.FC<{ words: W[]; keys: string[] }> = ({ words, keys }) => {
  const { t } = useT();
  const pages: W[][] = [];
  let cur: W[] = [];
  words.forEach((w, i) => {
    cur.push(w);
    const nx = words[i + 1];
    const brk = /[.,;:?!¿]$/.test(w.w) || cur.length >= 4 || !nx || nx.sent !== w.sent || nx.s - w.e > 0.25;
    if (brk) {
      pages.push(cur);
      cur = [];
    }
  });
  const pg = pages.find((p, i) => t >= p[0].s - 0.05 && t < (pages[i + 1] ? pages[i + 1][0].s - 0.05 : p[p.length - 1].e + 0.6));
  if (!pg) return null;
  const norm = (s: string) => s.toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/[^a-z0-9.%ñ]/g, "");
  return (
    <div style={{ position: "absolute", top: 230, left: 70, right: 70, display: "flex", flexWrap: "wrap", justifyContent: "center", gap: "4px 24px", fontFamily: SANS }}>
      {pg.map((w, i) => {
        const on = t >= w.s - 0.03;
        const act = on && t < w.e + 0.05;
        const key = keys.includes(norm(w.w));
        return (
          <span key={i} style={{ fontSize: key ? 70 : 60, fontWeight: on ? 850 : 500, lineHeight: 1.15,
            color: key && on ? GOLD2 : on ? "#ffffff" : "rgba(255,255,255,0.45)",
            transform: `scale(${act ? 1.06 : 1})`, display: "inline-block",
            textShadow: key && on ? "0 0 24px rgba(212,175,55,0.55), 0 4px 14px rgba(0,0,0,0.8)" : "0 4px 14px rgba(0,0,0,0.85)" }}>{w.w}</span>
        );
      })}
    </div>
  );
};

// ── Iconos dibujados (SVG propios).
export const ICON: Record<string, React.ReactNode> = {
  azufre: <text x="50" y="66" textAnchor="middle" fontSize="48" fontWeight="900" fill="#2b2100" fontFamily="Montserrat">S</text>,
  gota: <path d="M50 12 C50 12 22 46 22 64 a28 28 0 0 0 56 0 C78 46 50 12 50 12Z" fill="#7ec8ff" />,
  sudor: <g fill="#9fd8ff"><path d="M32 18 C32 18 16 40 16 52 a16 16 0 0 0 32 0 C48 40 32 18 32 18Z" /><path d="M68 34 C68 34 54 54 54 64 a14 14 0 0 0 28 0 C82 54 68 34 68 34Z" /></g>,
  ph: <g><rect x="34" y="10" width="32" height="80" rx="8" fill="#fff" /><rect x="34" y="52" width="32" height="38" rx="0" fill="#f0a640" /><text x="50" y="40" textAnchor="middle" fontSize="20" fontWeight="900" fill="#222" fontFamily="Montserrat">pH</text></g>,
  perfume: <g><rect x="40" y="10" width="20" height="14" rx="3" fill={GOLD} /><rect x="24" y="28" width="52" height="60" rx="14" fill="#f6c6de" stroke="#fff" strokeWidth="3" /></g>,
  crema: <g><rect x="22" y="40" width="56" height="44" rx="10" fill="#fff" /><rect x="18" y="28" width="64" height="16" rx="6" fill={GOLD} /></g>,
  piscina: <g fill="none" stroke="#6fd0ff" strokeWidth="7" strokeLinecap="round"><path d="M12 44 q10 -10 19 0 t19 0 t19 0 t19 0" /><path d="M12 66 q10 -10 19 0 t19 0 t19 0 t19 0" /></g>,
  seco: <g><circle cx="50" cy="50" r="22" fill={GOLD2} />{[0, 45, 90, 135, 180, 225, 270, 315].map((a) => <rect key={a} x="47" y="8" width="6" height="16" rx="3" fill={GOLD2} transform={`rotate(${a} 50 50)`} />)}</g>,
  estuche: <g><rect x="14" y="34" width="72" height="50" rx="8" fill="#2a2a30" stroke={GOLD} strokeWidth="4" /><rect x="14" y="22" width="72" height="18" rx="6" fill="#3a3a42" stroke={GOLD} strokeWidth="4" /></g>,
  limpieza: <g><rect x="36" y="30" width="28" height="58" rx="8" fill="#e9eef7" /><rect x="40" y="14" width="20" height="18" rx="4" fill="#8fd6c9" /></g>,
  check: <path d="M22 52 l18 18 l38 -40" fill="none" stroke="#5fe39a" strokeWidth="12" strokeLinecap="round" strokeLinejoin="round" />,
  x: <g stroke="#ff5b4a" strokeWidth="12" strokeLinecap="round"><path d="M26 26 L74 74" /><path d="M74 26 L26 74" /></g>,
  alerta: <g><path d="M50 10 L92 86 H8 Z" fill="#ffcc33" /><rect x="46" y="34" width="8" height="30" rx="4" fill="#222" /><circle cx="50" cy="74" r="5" fill="#222" /></g>,
  persona: <g fill="#e8e8ec"><circle cx="50" cy="32" r="18" /><path d="M16 92 q34 -50 68 0Z" /></g>,
  negocio: <g><rect x="16" y="40" width="68" height="46" rx="6" fill="#e8e8ec" /><path d="M10 42 L22 18 H78 L90 42Z" fill={GOLD} /><rect x="42" y="58" width="16" height="28" fill="#2a2a30" /></g>,
};
export const Icono: React.FC<{ k: string; size?: number; ring?: boolean }> = ({ k, size = 130, ring = true }) => (
  <div style={{ width: size, height: size, borderRadius: 28, background: ring ? "rgba(255,255,255,0.08)" : "transparent", border: ring ? "2px solid rgba(255,255,255,0.25)" : "none",
    display: "flex", alignItems: "center", justifyContent: "center", backdropFilter: "blur(6px)" }}>
    <svg viewBox="0 0 100 100" width={size * 0.72} height={size * 0.72}>{k === "azufre" ? <circle cx="50" cy="50" r="38" fill={GOLD2} /> : null}{ICON[k]}</svg>
  </div>
);

const Particulas: React.FC<{ w: Extract<Widget, { type: "particulas" }> }> = ({ w }) => {
  const { f, fps, t } = useT();
  const o = pop(f, fps, w.at, w.until);
  const N = 18;
  return (
    <AbsoluteFill style={{ opacity: o }}>
      {Array.from({ length: N }).map((_, i) => {
        const seed = (i * 97) % 360;
        const life = ((t - w.at) * 0.35 + i / N) % 1;
        const ang = (seed / 180) * Math.PI;
        const r0 = 520;
        const r = r0 * (1 - life * 0.75);
        const x = 540 + Math.cos(ang) * r;
        const y = 860 + Math.sin(ang) * r * 0.75;
        const s = 46 + (i % 3) * 10;
        return (
          <div key={i} style={{ position: "absolute", left: x - s / 2, top: y - s / 2, width: s, height: s, borderRadius: "50%",
            background: `radial-gradient(circle at 35% 30%, #fff6c4, ${GOLD2} 45%, #b8901f)`, opacity: Math.sin(life * Math.PI),
            display: "flex", alignItems: "center", justifyContent: "center", fontFamily: SANS, fontWeight: 900, fontSize: s * 0.5, color: "#3a2c00",
            boxShadow: "0 0 18px rgba(243,217,122,0.6)" }}>S</div>
        );
      })}
    </AbsoluteFill>
  );
};

const Iconos: React.FC<{ w: Extract<Widget, { type: "iconos" }> }> = ({ w }) => {
  const { f, fps } = useT();
  const n = w.items.length;
  return (
    <div style={{ position: "absolute", top: 1100, left: 40, right: 40, display: "flex", justifyContent: "center", gap: n > 4 ? 14 : 26 }}>
      {w.items.map((it, i) => {
        const o = pop(f, fps, it.at, w.until);
        return (
          <div key={i} style={{ opacity: o, transform: `translateY(${(1 - o) * 60}px) scale(${0.6 + 0.4 * o})`, textAlign: "center", fontFamily: SANS, color: "#fff", width: n > 4 ? 170 : 190 }}>
            <div style={{ display: "flex", justifyContent: "center" }}><Icono k={it.icon} size={n > 4 ? 140 : 160} /></div>
            <div style={{ marginTop: 12, fontWeight: 800, fontSize: n > 4 ? 26 : 30, letterSpacing: 1 }}>{it.label}</div>
          </div>
        );
      })}
    </div>
  );
};

const Sello: React.FC<{ w: Extract<Widget, { type: "sello" }> }> = ({ w }) => {
  const { f, fps } = useT();
  const o = pop(f, fps, w.at, w.until);
  const x = w.tachar === undefined ? 0 : interpolate(f, [w.tachar * fps, w.tachar * fps + 8], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const c = w.color ?? "#ff5b4a";
  return (
    <div style={{ position: "absolute", top: 1120, left: 0, right: 0, display: "flex", justifyContent: "center", opacity: o }}>
      <div style={{ position: "relative", transform: `rotate(-7deg) scale(${2 - o})`, padding: "14px 40px", border: `7px solid ${c}`, borderRadius: 16,
        color: c, fontFamily: SANS, fontWeight: 900, fontSize: 76, letterSpacing: 2, background: "rgba(255,255,255,0.94)" }}>
        {w.text}
        <div style={{ position: "absolute", left: -10, top: "50%", height: 12, width: `${x * 110}%`, background: c, borderRadius: 6, transform: "rotate(-12deg)" }} />
      </div>
    </div>
  );
};

const Moneda: React.FC<{ w: Extract<Widget, { type: "moneda" }> }> = ({ w }) => {
  const { f, fps } = useT();
  const o = pop(f, fps, w.at, w.until);
  const spinY = interpolate(o, [0, 1], [90, 0]);
  return (
    <div style={{ position: "absolute", top: 1100, left: 0, right: 0, display: "flex", justifyContent: "center", opacity: o }}>
      <div style={{ width: 330, height: 180, borderRadius: "50%", background: SILVER, border: "6px solid #f5f6f8", transform: `perspective(800px) rotateY(${spinY}deg)`,
        boxShadow: "0 18px 40px rgba(0,0,0,0.6), inset 0 -8px 18px rgba(0,0,0,0.25)", display: "flex", alignItems: "center", justifyContent: "center",
        fontFamily: SERIF, fontWeight: 700, fontSize: 104, color: "#2b2d33", textShadow: "0 2px 0 rgba(255,255,255,0.7)" }}>{w.text}</div>
    </div>
  );
};

const Barra: React.FC<{ w: Extract<Widget, { type: "barra" }> }> = ({ w }) => {
  const { f, fps } = useT();
  const o = pop(f, fps, w.at, w.until);
  const ga = interpolate(f, [w.at * fps, w.at * fps + 24], [0, w.a], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const gb = w.b && w.bAt !== undefined ? interpolate(f, [w.bAt * fps, w.bAt * fps + 14], [0, w.b], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }) : 0;
  return (
    <div style={{ position: "absolute", top: 1290, left: 110, right: 110, opacity: o, fontFamily: SANS }}>
      <div style={{ height: 96, borderRadius: 48, background: "rgba(255,255,255,0.08)", border: "2px solid rgba(255,255,255,0.3)", display: "flex", overflow: "hidden" }}>
        <div style={{ width: `${ga}%`, background: SILVER, display: "flex", alignItems: "center", justifyContent: "center", color: "#25272c", fontWeight: 900, fontSize: 40, whiteSpace: "nowrap" }}>{w.la}</div>
        <div style={{ width: `${gb}%`, background: "linear-gradient(180deg,#f0a77a,#b8632f)", display: "flex", alignItems: "center", justifyContent: "center", color: "#fff", fontWeight: 900, fontSize: 26 }}>{gb > 3 ? "Cu" : ""}</div>
      </div>
      {w.lb && gb > 0 ? <div style={{ marginTop: 18, textAlign: "right", color: "#f0b48a", fontWeight: 850, fontSize: 38 }}>{w.lb}</div> : null}
    </div>
  );
};

// Plata pura (se dobla) vs plata .925 (resiste).
const Doblar: React.FC<{ w: Extract<Widget, { type: "doblar" }> }> = ({ w }) => {
  const { f, fps } = useT();
  const o = pop(f, fps, w.at, w.until);
  const bend = interpolate(f, [w.at * fps + 10, w.at * fps + 40], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const s = pop(f, fps, w.strongAt, w.until);
  const bar = (curve: number, label: string, sub: string, ok: boolean, op: number) => (
    <div style={{ textAlign: "center", opacity: op, width: 380 }}>
      <svg viewBox="0 0 300 160" width={340} height={180}>
        <defs><linearGradient id={`g${label.replace(/[^A-Za-z0-9]/g, "")}`} x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#fff" /><stop offset="0.5" stopColor="#a9adb5" /><stop offset="1" stopColor="#eceef2" /></linearGradient></defs>
        <path d={`M20 80 Q150 ${80 + curve * 90} 280 80`} stroke={`url(#g${label.replace(/[^A-Za-z0-9]/g, "")})`} strokeWidth="34" fill="none" strokeLinecap="round" />
      </svg>
      <div style={{ fontFamily: SANS, color: "#fff", fontWeight: 900, fontSize: 38 }}>{label}</div>
      <div style={{ fontFamily: SANS, color: ok ? "#5fe39a" : "#ff8a7a", fontWeight: 800, fontSize: 30, marginTop: 6 }}>{sub}</div>
    </div>
  );
  return (
    <div style={{ position: "absolute", top: 1090, left: 0, right: 0, display: "flex", justifyContent: "center", gap: 20, opacity: o }}>
      {bar(bend, "PLATA PURA", "BLANDA", false, 1)}
      {bar(0, "PLATA .925", "RESISTENTE", true, s)}
    </div>
  );
};

const Productos: React.FC<{ w: Extract<Widget, { type: "productos" }> }> = ({ w }) => {
  const { f, fps } = useT();
  return (
    <div style={{ position: "absolute", top: 1090, left: 40, right: 40, display: "flex", justifyContent: "center", gap: 18 }}>
      {w.items.map((it, i) => {
        const o = pop(f, fps, it.at, w.until);
        return (
          <div key={i} style={{ opacity: o, transform: `translateY(${(1 - o) * 80}px) rotate(${(i - 1.5) * 3}deg)`, width: 230, textAlign: "center" }}>
            <Img src={staticFile(it.img)} style={{ width: 230, height: 230, objectFit: "cover", borderRadius: 22, border: `3px solid ${GOLD}`, boxShadow: "0 16px 34px rgba(0,0,0,0.55)" }} />
            <div style={{ fontFamily: SANS, fontWeight: 850, color: "#fff", fontSize: 30, marginTop: 12 }}>{it.label}</div>
          </div>
        );
      })}
    </div>
  );
};

const Numero: React.FC<{ w: Extract<Widget, { type: "numero" }> }> = ({ w }) => {
  const { f, fps } = useT();
  const o = pop(f, fps, w.at, w.until);
  return (
    <div style={{ position: "absolute", top: 1060, left: 0, right: 0, textAlign: "center", opacity: o, transform: `scale(${0.5 + 0.5 * o})` }}>
      <div style={{ fontFamily: SERIF, fontSize: 300, lineHeight: 1, background: `linear-gradient(180deg, ${GOLD2}, ${GOLD} 60%, #8a6d14)`, WebkitBackgroundClip: "text", color: "transparent",
        filter: "drop-shadow(0 12px 30px rgba(0,0,0,0.6))" }}>{w.n}</div>
      <div style={{ fontFamily: SANS, fontWeight: 900, color: "#fff", fontSize: 54, letterSpacing: 4, marginTop: -10 }}>{w.text}</div>
    </div>
  );
};

// Tarjeta de consejo: icono grande + ✓/✗.
const Consejo: React.FC<{ w: Extract<Widget, { type: "consejo" }> }> = ({ w }) => {
  const { f, fps } = useT();
  const o = pop(f, fps, w.at, w.until);
  const m = pop(f, fps, w.at + 0.6, w.until);
  return (
    <div style={{ position: "absolute", top: 1080, left: 0, right: 0, display: "flex", justifyContent: "center", opacity: o, transform: `translateX(${(1 - o) * 200}px)` }}>
      <div style={{ width: 860, padding: "34px 40px", borderRadius: 40, background: "rgba(255,255,255,0.07)", border: "2px solid rgba(255,255,255,0.22)", backdropFilter: "blur(10px)",
        display: "flex", alignItems: "center", gap: 34, boxShadow: "0 20px 50px rgba(0,0,0,0.45)" }}>
        <div style={{ position: "relative" }}>
          <Icono k={w.icon} size={210} />
          <div style={{ position: "absolute", right: -26, bottom: -26, transform: `scale(${m})` }}>
            <div style={{ width: 92, height: 92, borderRadius: "50%", background: "#111", border: `4px solid ${w.x ? "#ff5b4a" : "#5fe39a"}`, display: "flex", alignItems: "center", justifyContent: "center" }}>
              <svg viewBox="0 0 100 100" width={64} height={64}>{w.x ? ICON.x : ICON.check}</svg>
            </div>
          </div>
        </div>
        <div style={{ fontFamily: SANS, color: "#fff" }}>
          <div style={{ fontWeight: 900, fontSize: 50, lineHeight: 1.1 }}>{w.good}</div>
          {w.bad ? <div style={{ fontWeight: 700, fontSize: 34, color: "#ff9b8f", marginTop: 12 }}>{w.bad}</div> : null}
        </div>
      </div>
    </div>
  );
};

// Cierre: logotipo real sobre tarjeta blanca + web + seguir.
const Cierre: React.FC<{ w: Extract<Widget, { type: "cierre" }> }> = ({ w }) => {
  const { f, fps } = useT();
  const o = pop(f, fps, w.at, w.until);
  const b = pop(f, fps, w.at + 0.5, w.until);
  return (
    <AbsoluteFill style={{ background: `rgba(6,6,7,${0.82 * o})`, alignItems: "center", justifyContent: "center" }}>
      <div style={{ opacity: o, transform: `scale(${0.85 + 0.15 * o})`, textAlign: "center" }}>
        <div style={{ width: 640, height: 640, borderRadius: 48, overflow: "hidden", background: "#fff", boxShadow: `0 0 0 6px ${GOLD}, 0 30px 80px rgba(0,0,0,0.6)`, margin: "0 auto" }}>
          <Img src={staticFile("paco/marca/logo.jpg")} style={{ width: 640, height: 640 }} />
        </div>
        {w.web ? <div style={{ marginTop: 50, fontFamily: SANS, fontWeight: 800, fontSize: 58, color: "#fff", letterSpacing: 1, opacity: b }}>{w.web}</div> : null}
        {w.follow ? (
          <div style={{ marginTop: 34, display: "inline-block", padding: "20px 64px", borderRadius: 60, background: `linear-gradient(180deg, ${GOLD2}, ${GOLD})`, color: INK,
            fontFamily: SANS, fontWeight: 900, fontSize: 50, transform: `scale(${b})` }}>{w.follow}</div>
        ) : null}
      </div>
    </AbsoluteFill>
  );
};

// Destello metálico diagonal en los cambios de escena.
const Destello: React.FC<{ at: number }> = ({ at }) => {
  const { f, fps } = useT();
  const u = (f - at * fps) / 14;
  if (u < 0 || u > 1) return null;
  return (
    <AbsoluteFill style={{ pointerEvents: "none", overflow: "hidden" }}>
      <div style={{ position: "absolute", top: -400, bottom: -400, width: 260, left: interpolate(u, [0, 1], [-500, 1500]), transform: "rotate(18deg)",
        background: "linear-gradient(90deg, transparent, rgba(255,255,255,0.55), transparent)", filter: "blur(6px)" }} />
      <AbsoluteFill style={{ background: "#fff", opacity: interpolate(u, [0, 0.15, 0.5], [0, 0.35, 0], { extrapolateRight: "clamp" }) }} />
    </AbsoluteFill>
  );
};

export const PacoPlata: React.FC<PacoProps> = (p) => {
  const { t } = useT();
  const { fps } = useVideoConfig();
  const W = (w: Widget) => {
    if (t < w.at - 0.3 || t > w.until + 0.3) return null;
    switch (w.type) {
      case "particulas": return <Particulas w={w} />;
      case "iconos": return <Iconos w={w} />;
      case "sello": return <Sello w={w} />;
      case "moneda": return <Moneda w={w} />;
      case "barra": return <Barra w={w} />;
      case "doblar": return <Doblar w={w} />;
      case "productos": return <Productos w={w} />;
      case "numero": return <Numero w={w} />;
      case "consejo": return <Consejo w={w} />;
      case "cierre": return <Cierre w={w} />;
    }
  };
  return (
    <AbsoluteFill style={{ backgroundColor: INK }}>
      <Fondo />
      {p.heroes.filter((h) => t >= h.at - 0.3 && t < h.until + 0.3).map((h, i) => <Pieza key={i} h={h} />)}
      {p.meter ? <Medidor heroes={p.heroes} at={p.meter.at} until={p.meter.until} /> : null}
      {p.widgets.filter((w) => w.type !== "cierre").map((w, i) => <React.Fragment key={i}>{W(w)}</React.Fragment>)}
      {p.chapters.filter((c) => t >= c.at - 0.3 && t < c.until + 0.3).map((c, i) => <Capitulo key={i} c={c} />)}
      {p.tags.filter((g) => t >= g.at - 0.3 && t < g.until + 0.3).map((g, i) => <Etiqueta key={i} g={g} i={0} />)}
      {p.widgets.filter((w) => w.type === "cierre").map((w, i) => <React.Fragment key={i}>{W(w)}</React.Fragment>)}
      <Subtitulos words={p.words} keys={p.keywords ?? []} />
      {(p.glints ?? []).map((g, i) => <Destello key={i} at={g} />)}
      <Audio src={staticFile(p.voz)} />
      {(p.sfx ?? []).map((s, i) => (
        <Sequence key={i} from={Math.max(0, Math.round(s.t * fps))} layout="none">
          <Audio src={staticFile(s.src)} volume={s.vol ?? 0.5} />
        </Sequence>
      ))}
    </AbsoluteFill>
  );
};
