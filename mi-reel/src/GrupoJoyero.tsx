import React from "react";
import "@fontsource/fraunces/600.css";
import "@fontsource/fraunces/700.css";
import "@fontsource/fraunces/600-italic.css";
import "@fontsource/manrope/500.css";
import "@fontsource/manrope/700.css";
import "@fontsource/manrope/800.css";
import { AbsoluteFill, CalculateMetadataFunction, Easing, Img, interpolate, OffthreadVideo, Sequence, spring, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { geoMercator, geoPath, GeoPermissibleObjects } from "d3-geo";
import { feature } from "topojson-client";
import world from "world-atlas/countries-50m.json";

// Grupo Joyero — plantilla de anuncios sin rostro (audio + tomas de producto). Identidad tomada de grupojoyero.mx:
// negro cálido #17150F, crema #F1EDE6, dorado #D9B860 (logo ≈ #BF9F4D); Fraunces (titulares) y Manrope (texto/etiquetas).
// Lenguaje: widgets de vidrio oscuro traslúcido con filo dorado, números en degradado dorado, subtítulos en cápsula de vidrio.
export const G = { ink: "#17150F", cream: "#F1EDE6", gold: "#D9B860", goldD: "#B8923A", sand: "#E2DBCF" };
const SERIF = "Fraunces, Georgia, serif";
const SANS = "Manrope, system-ui, sans-serif";

export type Word = [number, number, string];
export type Shot = { src: string; at: number; until: number; fx?: number };
export type Item = [number, string, string, string?]; // [t, nombre, dato, imagen]
export type Card =
  | { type: "stat"; at: number; until: number; label: string; value: string; sub: string; y?: number }
  | { type: "cats"; at: number; until: number; title: string; items: Item[]; y?: number }
  | { type: "badge"; at: number; until: number; big: string; small: string; y?: number }
  | { type: "map"; at: number; until: number; title: string; sub: string; mode: "taxco" | "mexico" }
  | { type: "phone"; at: number; until: number; from?: number; to?: number }
  | { type: "url"; at: number; until: number; text: string; y?: number }
  | { type: "strip"; at: number; until: number; items: [string, string][]; y?: number }
  | { type: "chips"; at: number; until: number; items: [number, string][]; y?: number; title?: string }
  | { type: "tiers"; at: number; until: number; title: string; items: [number, string, string][]; y?: number };
export type GJProps = {
  duration: number; shots: Shot[]; words: Word[]; highlight?: string[]; cards?: Card[];
  intro?: { until: number }; outro?: { at: number; line: string; sub: string }; captionY?: number;
};
export const calcGJ: CalculateMetadataFunction<GJProps> = ({ props }) => ({ durationInFrames: Math.ceil(props.duration * 30) });

const useT = () => { const frame = useCurrentFrame(); const { fps } = useVideoConfig(); return { t: frame / fps, frame, fps }; };
const cl = { extrapolateLeft: "clamp" as const, extrapolateRight: "clamp" as const };
const sp = (frame: number, fps: number, at: number, d = 15) => spring({ frame: frame - at * fps, fps, config: { damping: d, stiffness: 160, mass: 0.7 } });
const life = (t: number, at: number, until: number) => interpolate(t, [at, at + 0.14], [0, 1], cl) * interpolate(t, [until - 0.2, until], [1, 0], cl);
const bare = (w: string) => w.toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/[^\w.]/g, "");
const glass = (x: React.CSSProperties = {}): React.CSSProperties => ({
  background: "linear-gradient(140deg, rgba(241,237,230,0.16), rgba(23,21,15,0.58))",
  backdropFilter: "blur(24px) saturate(1.2)", WebkitBackdropFilter: "blur(24px) saturate(1.2)",
  border: "1.5px solid rgba(217,184,96,0.45)", borderRadius: 36,
  boxShadow: "0 22px 54px rgba(0,0,0,0.42), inset 0 1px 0 rgba(241,237,230,0.32)", ...x,
});
const goldText: React.CSSProperties = { background: `linear-gradient(180deg, #F3DD9B 0%, ${G.gold} 48%, ${G.goldD} 100%)`, WebkitBackgroundClip: "text", backgroundClip: "text", color: "transparent", WebkitTextFillColor: "transparent" };
const Label: React.FC<{ children: React.ReactNode; c?: string }> = ({ children, c = G.gold }) => (
  <span style={{ fontFamily: SANS, fontWeight: 800, fontSize: 25, letterSpacing: 5.5, color: c, textTransform: "uppercase" }}>{children}</span>
);

// ---------- tomas: corte con micro-zoom y destello crema ----------
const Shots: React.FC<{ shots: Shot[] }> = ({ shots }) => (
  <>
    {shots.map((s, i) => {
      const n = Math.max(1, Math.round((s.until - s.at) * 30));
      return (
        <Sequence key={i} from={Math.round(s.at * 30)} durationInFrames={n + 2}>
          <ShotView src={s.src} n={n} flip={i % 2 === 1} />
        </Sequence>
      );
    })}
  </>
);
const ShotView: React.FC<{ src: string; n: number; flip: boolean }> = ({ src, n, flip }) => {
  const f = useCurrentFrame();
  const z = interpolate(f, [0, n], flip ? [1.09, 1.0] : [1.0, 1.09], cl) + interpolate(f, [0, 6], [0.05, 0], { ...cl, easing: Easing.out(Easing.cubic) });
  return (
    <AbsoluteFill style={{ transform: `scale(${z})`, transformOrigin: "50% 45%" }}>
      <OffthreadVideo src={staticFile(src)} muted style={{ width: "100%", height: "100%", objectFit: "cover" }} />
    </AbsoluteFill>
  );
};
const Flash: React.FC<{ at: number[] }> = ({ at }) => {
  const { t } = useT(); let o = 0;
  for (const c of at) { const d = t - c; if (d > -0.03 && d < 0.2) o = Math.max(o, d < 0 ? 0.3 * (1 + d / 0.03) : 0.3 * (1 - d / 0.2)); }
  return o > 0 ? <AbsoluteFill style={{ background: G.cream, opacity: o }} /> : null;
};

// mide el ancho real del texto con la fuente cargada, para ajustar el tamaño y que nunca se salga del widget
let _ctx: CanvasRenderingContext2D | null = null;
const textW = (txt: string, size: number, opt: { italic?: boolean; weight?: number; family?: string } = {}) => {
  if (!_ctx && typeof document !== "undefined") _ctx = document.createElement("canvas").getContext("2d");
  if (!_ctx) return txt.length * size * 0.6;
  _ctx.font = `${opt.italic ? "italic " : ""}${opt.weight ?? 600} ${size}px ${opt.family ?? SERIF}`;
  return _ctx.measureText(txt).width * 1.15;   // margen: la fuente web puede no estar lista al medir
};
const fitSize = (parts: { t: string; italic?: boolean; weight?: number }[], base: number, avail: number, gap: number, min = 40) => {
  const w = parts.reduce((a, p) => a + textW(p.t, base, p), 0) + gap * Math.max(0, parts.length - 1);
  return w <= avail ? base : Math.max(min, Math.floor(base * avail / w));
};

// ---------- subtítulos ----------
const pageCache = new WeakMap<Word[], [number, number][]>();
const pagesOf = (W: Word[]) => {
  if (pageCache.has(W)) return pageCache.get(W)!;
  const pg: [number, number][] = []; let s0 = 0;
  W.forEach(([, e, w], i) => { const nx = W[i + 1]; if (/[.,:?¿!;]$/.test(w) || !nx || nx[0] - e > 0.35 || i - s0 === 3) { pg.push([s0, i + 1]); s0 = i + 1; } });
  pageCache.set(W, pg); return pg;
};
const Captions: React.FC<{ p: GJProps }> = ({ p }) => {
  const { t, frame, fps } = useT(); const W = p.words, pg = pagesOf(W);
  let cur = -1;
  for (let i = 0; i < pg.length; i++) {
    const [a, b] = pg[i], t0 = W[a][0] - 0.02, t1 = Math.min(W[b - 1][1] + 0.3, i + 1 < pg.length ? W[pg[i + 1][0]][0] - 0.02 : 999);
    if (t >= t0 && t < t1) { cur = i; break; }
  }
  if (cur < 0) return null;
  const [a, b] = pg[cur], ws = W.slice(a, b), hl = new Set((p.highlight ?? []).map(bare));
  const q = sp(frame, fps, W[a][0], 18);
  // tamaño que cabe en la cápsula (980 - márgenes), contando la palabra activa agrandada 5 %
  const fs = fitSize(ws.map(([, , w]) => ({ t: w, italic: hl.has(bare(w)), weight: hl.has(bare(w)) ? 700 : 600 })), 76, (980 - 92) / 1.06 - 24, 20);
  return (
    <div style={{ position: "absolute", top: p.captionY ?? 1330, left: 0, right: 0, display: "flex", justifyContent: "center", transform: `translateY(${(1 - q) * 20}px) scale(${0.95 + 0.05 * q})` }}>
      <div style={{ ...glass({ borderRadius: 999, padding: "20px 46px 22px", maxWidth: 980 }), display: "flex", gap: 20, alignItems: "baseline", flexWrap: "nowrap" }}>
        {ws.map(([s, e, w], k) => {
          const on = t >= s - 0.02, now = on && t < e + 0.02, key = hl.has(bare(w));
          return <span key={k} style={{ fontFamily: SERIF, fontWeight: key ? 700 : 600, fontStyle: key ? "italic" : "normal", fontSize: fs, lineHeight: 1.1, whiteSpace: "nowrap",
            color: key || now ? G.gold : G.cream, opacity: on ? 1 : 0.3, textShadow: "0 3px 12px rgba(0,0,0,0.5)", transform: `scale(${now ? 1.05 : 1})`, display: "inline-block" }}>{w}</span>;
        })}
      </div>
    </div>
  );
};

// ---------- widgets ----------
const StatCard: React.FC<{ c: Extract<Card, { type: "stat" }> }> = ({ c }) => {
  const { t, frame, fps } = useT(); const a = life(t, c.at, c.until), q = sp(frame, fps, c.at, 14); if (a <= 0) return null;
  const n = parseInt(c.value.replace(/\D/g, "")) || 0, shown = c.value.includes("+") ? Math.round(interpolate(t, [c.at + 0.1, c.at + 0.9], [0, n], { ...cl, easing: Easing.out(Easing.cubic) })) : null;
  return (
    <div style={{ position: "absolute", left: 60, top: c.y ?? 250, opacity: a, transform: `translateY(${(1 - q) * 50}px) scale(${0.93 + 0.07 * q})`, transformOrigin: "left top" }}>
      <div style={{ ...glass(), padding: "28px 52px 34px", maxWidth: 960 }}>
        <Label>{c.label}</Label>
        <div style={{ fontFamily: SERIF, fontWeight: 700, fontSize: c.value.length > 7 ? 118 : c.value.length > 4 ? 150 : 210, lineHeight: 1.05, marginTop: 4, ...goldText }}>{shown !== null ? `+${shown}` : c.value}</div>
        <div style={{ fontFamily: SERIF, fontWeight: 600, fontStyle: "italic", fontSize: 58, color: G.cream, marginTop: -6 }}>{c.sub}</div>
      </div>
    </div>
  );
};
const CatsCard: React.FC<{ c: Extract<Card, { type: "cats" }> }> = ({ c }) => {
  const { t, frame, fps } = useT(); const a = life(t, c.at, c.until); if (a <= 0) return null;
  const q0 = sp(frame, fps, c.at, 16);
  return (
    <div style={{ position: "absolute", right: 56, top: c.y ?? 230, width: 560, opacity: a, transform: `translateX(${(1 - q0) * 80}px)` }}>
      <div style={{ ...glass(), padding: "26px 30px 22px" }}>
        <Label>{c.title}</Label>
        <div style={{ marginTop: 12 }}>
          {c.items.map(([at, name, dato, img], k) => {
            const q = sp(frame, fps, at, 13);
            if (t < at - 0.05) return <div key={k} style={{ height: 112 }} />;
            return (
              <div key={k} style={{ height: 112, display: "flex", alignItems: "center", gap: 20, opacity: q, transform: `translateX(${(1 - q) * 60}px)` }}>
                {img ? <Img src={staticFile(img)} style={{ width: 88, height: 88, borderRadius: 44, objectFit: "cover", border: `3px solid ${G.gold}` }} /> : <div style={{ width: 88 }} />}
                <div style={{ flex: 1 }}>
                  <div style={{ fontFamily: SERIF, fontWeight: 700, fontSize: 54, color: G.cream, lineHeight: 1 }}>{name}</div>
                  <div style={{ fontFamily: SANS, fontWeight: 800, fontSize: 25, letterSpacing: 3, color: G.gold, marginTop: 4, textTransform: "uppercase" }}>{dato}</div>
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
};
const Badge: React.FC<{ c: Extract<Card, { type: "badge" }> }> = ({ c }) => {
  const { t, frame, fps } = useT(); const a = life(t, c.at, c.until), q = sp(frame, fps, c.at, 12); if (a <= 0) return null;
  const sweep = interpolate(t, [c.at, c.at + 0.9], [0, 1], { ...cl, easing: Easing.out(Easing.cubic) });
  return (
    <div style={{ position: "absolute", left: 0, right: 0, top: c.y ?? 330, display: "flex", justifyContent: "center", opacity: a, transform: `scale(${0.8 + 0.2 * q})` }}>
      <div style={{ ...glass({ borderRadius: 999, width: 470, height: 470, display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", position: "relative" }) }}>
        <svg width="470" height="470" viewBox="0 0 470 470" style={{ position: "absolute", inset: 0 }}>
          <circle cx="235" cy="235" r="214" fill="none" stroke={G.gold} strokeWidth="3" strokeDasharray={`${1345 * sweep} 1345`} transform="rotate(-90 235 235)" strokeLinecap="round" />
        </svg>
        <Label>{c.small}</Label>
        <div style={{ fontFamily: SERIF, fontWeight: 700, fontSize: 190, lineHeight: 1, marginTop: 6, ...goldText }}>{c.big}</div>
      </div>
    </div>
  );
};

const MEX = (() => {
  const w = world as unknown as { objects: { countries: unknown } };
  const fc = feature(w as never, w.objects.countries as never) as unknown as { features: { id: string }[] };
  return fc.features.find((f) => f.id === "484")! as unknown as GeoPermissibleObjects;
})();
const MapCard: React.FC<{ c: Extract<Card, { type: "map" }> }> = ({ c }) => {
  const { t, frame, fps } = useT(); const a = life(t, c.at, c.until), q = sp(frame, fps, c.at, 15); if (a <= 0) return null;
  const W = 880, H = 640, proj = geoMercator().fitExtent([[40, 30], [W - 40, H - 30]], MEX as never), path = geoPath(proj);
  const d = path(MEX) ?? "", [px, py] = proj([-99.605, 18.556]) as [number, number];
  const pulse = (k: number) => ((t * 0.9 + k / 3) % 1);
  const fill = c.mode === "mexico" ? interpolate(t, [c.at, c.at + 0.7], [0.22, 0.62], cl) : 0.22;
  return (
    <>
      <AbsoluteFill style={{ background: `rgba(23,21,15,${0.62 * a})` }} />
      <div style={{ position: "absolute", left: 0, right: 0, top: 330, display: "flex", justifyContent: "center", opacity: a, transform: `translateY(${(1 - q) * 60}px) scale(${0.95 + 0.05 * q})` }}>
        <div style={{ ...glass({ padding: "30px 30px 34px" }) }}>
          <div style={{ padding: "0 14px" }}><Label>{c.sub}</Label>
            <div style={{ fontFamily: SERIF, fontWeight: 700, fontSize: 84, color: G.cream, lineHeight: 1.05, marginTop: 6 }}>{c.title}</div></div>
          <svg width={W} height={H} viewBox={`0 0 ${W} ${H}`}>
            <path d={d} fill={G.gold} fillOpacity={fill} stroke={G.gold} strokeWidth={3} strokeLinejoin="round" />
            {[0, 1, 2].map((k) => <circle key={k} cx={px} cy={py} r={14 + pulse(k) * (c.mode === "mexico" ? 300 : 120)} fill="none" stroke={G.gold} strokeWidth={4} opacity={(1 - pulse(k)) * 0.8} />)}
            <circle cx={px} cy={py} r={17} fill={G.cream} stroke={G.gold} strokeWidth={6} />
          </svg>
          <div style={{ display: "flex", alignItems: "center", gap: 14, padding: "0 14px" }}>
            <div style={{ width: 14, height: 14, borderRadius: 7, background: G.cream, border: `4px solid ${G.gold}` }} />
            <div style={{ fontFamily: SANS, fontWeight: 800, fontSize: 30, letterSpacing: 4, color: G.cream }}>TAXCO · GUERRERO</div>
          </div>
        </div>
      </div>
    </>
  );
};
const Phone: React.FC<{ c: Extract<Card, { type: "phone" }> }> = ({ c }) => {
  const { t, frame, fps } = useT(); const a = life(t, c.at, c.until), q = sp(frame, fps, c.at, 14); if (a <= 0) return null;
  const k = interpolate(t, [c.at + 0.3, c.until - 0.2], [c.from ?? 0, c.to ?? 0.5], { ...cl, easing: Easing.inOut(Easing.sin) });
  const W = 560, H = 1090, imgH = 6400 * (W - 32) / 860, view = H - 40;
  return (
    <div style={{ position: "absolute", left: 0, right: 0, top: 150, display: "flex", justifyContent: "center", opacity: a, transform: `translateY(${(1 - q) * 120}px) rotate(${(1 - q) * 4}deg)` }}>
      <div style={{ width: W, height: H, borderRadius: 64, background: G.ink, border: `4px solid ${G.gold}`, boxShadow: "0 30px 80px rgba(0,0,0,0.55)", padding: 16, boxSizing: "border-box", overflow: "hidden" }}>
        <div style={{ width: "100%", height: view - 14, borderRadius: 48, overflow: "hidden", background: "#fff", position: "relative" }}>
          <Img src={staticFile("gj/site.jpg")} style={{ width: "100%", position: "absolute", top: -k * (imgH - view) }} />
        </div>
      </div>
    </div>
  );
};
const Url: React.FC<{ c: Extract<Card, { type: "url" }> }> = ({ c }) => {
  const { t, frame, fps } = useT(); const a = life(t, c.at, c.until), q = sp(frame, fps, c.at, 15); if (a <= 0) return null;
  const n = Math.floor(interpolate(t, [c.at + 0.15, c.at + 1.1], [0, c.text.length], cl));
  return (
    <div style={{ position: "absolute", left: 0, right: 0, top: c.y ?? 1160, display: "flex", justifyContent: "center", opacity: a, transform: `translateY(${(1 - q) * 40}px)` }}>
      <div style={{ ...glass({ borderRadius: 999, padding: "20px 54px 22px", display: "flex", alignItems: "center", gap: 20 }) }}>
        <div style={{ width: 22, height: 22, borderRadius: 11, background: G.gold }} />
        <span style={{ fontFamily: SANS, fontWeight: 800, fontSize: 62, letterSpacing: 1, color: G.cream }}>{c.text.slice(0, n)}<span style={{ color: G.gold, opacity: Math.sin(t * 12) > 0 ? 1 : 0 }}>|</span></span>
      </div>
    </div>
  );
};
const Strip: React.FC<{ c: Extract<Card, { type: "strip" }> }> = ({ c }) => {
  const { t } = useT(); const a = life(t, c.at, c.until); if (a <= 0) return null;
  const cw = 330, gap = 24, x = interpolate(t, [c.at, c.until], [60, 60 - (c.items.length * (cw + gap) - 1080 + 120)], { ...cl, easing: Easing.inOut(Easing.sin) });
  return (
    <div style={{ position: "absolute", left: 0, right: 0, top: c.y ?? 380, height: 520, opacity: a, overflow: "hidden" }}>
      {c.items.map(([name, img], i) => (
        <div key={i} style={{ ...glass({ borderRadius: 34, position: "absolute", left: x + i * (cw + gap), top: 0, width: cw, padding: 14 }) }}>
          <Img src={staticFile(img)} style={{ width: "100%", height: 360, objectFit: "cover", borderRadius: 24 }} />
          <div style={{ fontFamily: SERIF, fontWeight: 700, fontSize: 46, color: G.cream, textAlign: "center", marginTop: 14 }}>{name}</div>
        </div>
      ))}
    </div>
  );
};
const Chips: React.FC<{ c: Extract<Card, { type: "chips" }> }> = ({ c }) => {
  const { t, frame, fps } = useT(); const a = life(t, c.at, c.until); if (a <= 0) return null;
  return (
    <div style={{ position: "absolute", left: 60, top: c.y ?? 300, opacity: a }}>
      {c.title && <div style={{ marginBottom: 14 }}><Label>{c.title}</Label></div>}
      <div style={{ display: "flex", flexDirection: "column", gap: 16, alignItems: "flex-start" }}>
        {c.items.map(([at, text], k) => { if (t < at) return null; const q = sp(frame, fps, at, 13);
          return <div key={k} style={{ ...glass({ borderRadius: 999, padding: "16px 40px 18px" }), opacity: q, transform: `translateX(${(1 - q) * -90}px)` }}>
            <span style={{ fontFamily: SERIF, fontWeight: 700, fontStyle: "italic", fontSize: fitSize([{ t: text, italic: true, weight: 700 }], 66, 1080 - 120 - 80, 0), color: G.cream, whiteSpace: "nowrap" }}>{text}</span></div>; })}
      </div>
    </div>
  );
};

const Tiers: React.FC<{ c: Extract<Card, { type: "tiers" }> }> = ({ c }) => {
  const { t, frame, fps } = useT(); const a = life(t, c.at, c.until); if (a <= 0) return null;
  const q0 = sp(frame, fps, c.at, 16);
  return (
    <div style={{ position: "absolute", left: 60, right: 60, top: c.y ?? 250, opacity: a, transform: `translateY(${(1 - q0) * 60}px)` }}>
      <div style={{ ...glass(), padding: "26px 36px 22px" }}>
        <Label>{c.title}</Label>
        <div style={{ marginTop: 10 }}>
          {c.items.map(([at, pct, desde], k) => {
            const q = sp(frame, fps, at, 13); if (t < at - 0.05) return <div key={k} style={{ height: 150 }} />;
            const best = k === c.items.length - 1;
            return (
              <div key={k} style={{ height: 150, display: "flex", alignItems: "center", gap: 30, opacity: q, transform: `translateX(${(1 - q) * 80}px)`, borderTop: k ? "1.5px solid rgba(217,184,96,0.3)" : "none" }}>
                <div style={{ fontFamily: SERIF, fontWeight: 700, fontSize: 118, lineHeight: 1, minWidth: 250, ...goldText }}>{pct}</div>
                <div style={{ flex: 1 }}>
                  <div style={{ fontFamily: SANS, fontWeight: 800, fontSize: 26, letterSpacing: 4, color: G.gold }}>{best ? "EL MEJOR PRECIO" : "DE DESCUENTO"}</div>
                  <div style={{ fontFamily: SERIF, fontWeight: 600, fontStyle: "italic", fontSize: 56, color: G.cream }}>{desde}</div>
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
};

const Intro: React.FC<{ until: number }> = ({ until }) => {
  const { t, frame, fps } = useT(); if (t >= until) return null;
  const q = sp(frame, fps, 0.05, 18), o = interpolate(t, [until - 0.35, until], [1, 0], cl);
  return (
    <AbsoluteFill style={{ background: `radial-gradient(circle at 50% 45%, rgba(23,21,15,${0.55 * o}), rgba(23,21,15,${0.88 * o}))`, alignItems: "center", justifyContent: "center", opacity: o }}>
      <Img src={staticFile("gj/logo_dorado.png")} style={{ width: 640, transform: `scale(${0.85 + 0.15 * q})`, opacity: q }} />
    </AbsoluteFill>
  );
};
const Outro: React.FC<{ o: NonNullable<GJProps["outro"]> }> = ({ o }) => {
  const { t, frame, fps } = useT(); if (t < o.at) return null;
  const q = sp(frame, fps, o.at, 15), a = interpolate(t, [o.at, o.at + 0.2], [0, 1], cl);
  return (
    <AbsoluteFill style={{ background: `rgba(23,21,15,${0.84 * a})`, alignItems: "center", justifyContent: "center", flexDirection: "column", opacity: a }}>
      <Img src={staticFile("gj/logo_dorado.png")} style={{ width: 660, transform: `scale(${0.88 + 0.12 * q})` }} />
      <div style={{ width: 360, height: 3, background: G.gold, margin: "10px 0 40px", transform: `scaleX(${q})` }} />
      <div style={{ fontFamily: SANS, fontWeight: 800, fontSize: 82, color: G.cream, letterSpacing: 1, transform: `translateY(${(1 - q) * 30}px)` }}>{o.line}</div>
      <div style={{ marginTop: 22 }}><Label>{o.sub}</Label></div>
    </AbsoluteFill>
  );
};

export const GrupoJoyero: React.FC<GJProps> = (p) => {
  const { t } = useT(); const cards = p.cards ?? [];
  const outroOn = p.outro && t >= p.outro.at;
  const phoneOn = cards.some((c) => c.type === "phone" && t >= c.at && t < c.until), mapOn = cards.some((c) => c.type === "map" && t >= c.at && t < c.until);
  return (
    <AbsoluteFill style={{ background: G.ink }}>
      <Shots shots={p.shots} />
      <AbsoluteFill style={{ background: "linear-gradient(to bottom, rgba(23,21,15,0.45) 0%, rgba(23,21,15,0) 20%, rgba(23,21,15,0) 58%, rgba(23,21,15,0.62) 100%)" }} />
      {phoneOn && <AbsoluteFill style={{ background: "rgba(23,21,15,0.55)" }} />}
      {!outroOn && !(p.intro && t < p.intro.until) && !mapOn && !phoneOn && (
        <div style={{ position: "absolute", left: 48, top: 140, ...glass({ borderRadius: 26, padding: "8px 18px", boxShadow: "0 8px 20px rgba(0,0,0,0.3)" }) }}>
          <Img src={staticFile("gj/logo_dorado.png")} style={{ width: 150, display: "block" }} />
        </div>
      )}
      {cards.map((c, i) => c.type === "stat" ? <StatCard key={i} c={c} /> : c.type === "cats" ? <CatsCard key={i} c={c} /> : c.type === "badge" ? <Badge key={i} c={c} /> :
        c.type === "map" ? <MapCard key={i} c={c} /> : c.type === "phone" ? <Phone key={i} c={c} /> : c.type === "strip" ? <Strip key={i} c={c} /> : c.type === "chips" ? <Chips key={i} c={c} /> : c.type === "tiers" ? <Tiers key={i} c={c} /> : null)}
      {!outroOn && <Captions p={p} />}
      {cards.map((c, i) => c.type === "url" ? <Url key={`u${i}`} c={c} /> : null)}
      {p.intro && <Intro until={p.intro.until} />}
      {p.outro && <Outro o={p.outro} />}
      <Flash at={p.shots.slice(1).map((s) => s.at)} />
    </AbsoluteFill>
  );
};
