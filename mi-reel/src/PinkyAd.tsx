import React, { useEffect, useRef, useState } from "react";
import "@fontsource/montserrat/800.css";
import "@fontsource/montserrat/900.css";
import {
  AbsoluteFill,
  CalculateMetadataFunction,
  continueRender,
  delayRender,
  Easing,
  Img,
  interpolate,
  OffthreadVideo,
  spring,
  Sequence,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { geoOrthographic, geoPath, GeoPermissibleObjects } from "d3-geo";
import { feature } from "topojson-client";
import world from "world-atlas/countries-50m.json";

// Vestidos Pinky — plantilla guiada por datos (ver CLAUDE.md, sección Vestidos Pinky).
// Cada widget está medido sobre los anuncios de referencia del cliente (ad_1, ad_2, ad_4):
// subtítulos blancos a la altura del pecho, barras amarillas que se barren, listas apiladas en barras del
// mismo ancho, palabra fuerte en amarillo con brillo, píldora gris translúcida con precio verde neón y
// flecha, recuadro de vidrio con fajo de billetes y flecha en zigzag, URL tecleándose en barra amarilla,
// globo satelital que se acerca a México con la bandera, catálogo de la tienda en página curva y PiP circular.
export const Y = "#f7e01f";
const YG = "#ffe81a";
const NEON = "#3dff3d";
const FONT = "Montserrat, sans-serif";
// v4 (pedido dic 2026, referencia "fontes canva"): serif retro gruesa + caligrafía rosa. Alternativas OFL locales a las de Canva.
const SERIF = "PinkySerif, Georgia, serif", SCRIPT = "PinkyScript, cursive";
if (typeof document !== "undefined" && !(window as any).__pinkyFonts) {
  (window as any).__pinkyFonts = true;
  const h = delayRender("pinky fonts");
  Promise.all([
    new FontFace("PinkySerif", `url(${staticFile("pinky/fonts/fraunces-full.woff2")})`, { weight: "100 900" }),
    new FontFace("PinkyScript", `url(${staticFile("pinky/fonts/pacifico.woff2")})`),
  ].map((ff) => ff.load().then((x) => { (document as any).fonts.add(x); }))).then(() => continueRender(h), () => continueRender(h));
}

export type Word = [number, number, string, number?];
export type Overlay =
  | { type: "stack"; items: [number, string][]; until: number }
  | { type: "price"; at: number; until: number; value: string }
  | { type: "money"; at: number; until: number }
  | { type: "url"; at: number; until: number; text: string }
  | { type: "globe"; at: number; until: number }
  | { type: "catalog"; at: number; until: number; image: string }
  | { type: "icon"; at: number; until: number; src: string; x?: number; y?: number }
  | { type: "count"; at: number; until: number; n: number; total: number; image: string; label: string }
  | { type: "countgrid"; at: number; until: number; images: string[] }
  | { type: "card"; at: number; until: number; icon: string; title: string; sub?: string; side?: "l" | "r"; y?: number }
  | { type: "phone"; at: number; until: number; image?: string; y0?: number; y1?: number; video?: string; from?: number; pip?: PipTrack };
export type PipTrack = [number, number, number, number][]; // [t, cx, cy, faceW] in clip pixels (720x1280)
export type Broll = { src: string; at: number; until: number; from?: number; pip?: PipTrack };
export type PinkyProps = {
  clip: string;
  duration: number;
  words: Word[];
  cuts?: number[];            // jump cuts: zoom change
  flashes?: number[];         // scene changes / big transitions: white dip
  punches?: [number, number][];
  highlight?: string[];       // a page with one of these words goes on a yellow bar
  emph?: string[];            // these words go big, yellow, glowing
  overlays?: Overlay[];
  broll?: Broll[];
  captionY?: number;          // preferred vertical centre of the caption line (chest)
  faces?: [number, number, number, number][]; // [t, cx, cy, w] face box of the presenter in clip pixels (720x1280)
  look?: "pro";               // v2 (dic 2026): subtítulos refinados, vidrio rosa, teléfono con la tienda, texto detrás de la persona
  matte?: string;             // webm con alfa de la persona (matte.py) para el texto detrás
  studio?: string;            // v3: fondo de estudio que reemplaza la pared (imagen de referencia del cliente)
  cutout?: string;            // v3: persona recortada (matte erosionado, sin halo) para ponerla sobre `studio`
};

export const calcPinky: CalculateMetadataFunction<PinkyProps> = ({ props }) => ({
  durationInFrames: Math.ceil(props.duration * 30),
});

const useT = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  return { t: frame / fps, frame, fps };
};
const sp = (frame: number, fps: number, at: number, damping = 12) =>
  spring({ frame: frame - at * fps, fps, config: { damping, stiffness: 170, mass: 0.6 } });
const clamp = { extrapolateLeft: "clamp" as const, extrapolateRight: "clamp" as const };
const bare = (w: string) => w.toLowerCase().replace(/[^\wáéíóúñü%$]/g, "");
const fmt = (w: string) => w.replace(/^2000([.,]?)$/, "$$2,000$1").replace(/^1000([.,]?)$/, "$$1,000$1").replace(/^(\d+)\s?%$/, "$1%");
const life = (t: number, at: number, until: number) => interpolate(t, [until - 0.12, until], [1, 0], clamp) * (t >= at ? 1 : 0);
const wipe = (t: number, at: number, d = 0.2) => interpolate(t, [at, at + d], [0, 1], { ...clamp, easing: Easing.out(Easing.cubic) });
const SHADOW = "0 3px 6px rgba(0,0,0,0.55), 0 0 2px rgba(0,0,0,0.5)";
const txt = (size: number, color = "white"): React.CSSProperties => ({
  fontFamily: FONT, fontWeight: 900, fontSize: size, color, textTransform: "uppercase", letterSpacing: -size * 0.045,
  lineHeight: 1.02, whiteSpace: "nowrap",
});

// ---------- cámara ----------
const zoomAt = (p: PinkyProps, t: number) => {
  const keys = [...(p.punches ?? []), ...(p.cuts ?? []).map((c, i) => [c, i % 2 ? 0.0 : 0.07] as [number, number])].sort((a, b) => a[0] - b[0]);
  let z = 1 + 0.02 * Math.sin(t * 0.35);
  let cur = 0, last = -10;
  for (const [tp, a] of keys) if (t >= tp) { cur = a; last = tp; }
  const prev = keys.filter(([tp]) => tp < last).slice(-1)[0]?.[1] ?? 0;
  z += prev + (cur - prev) * Easing.out(Easing.cubic)(Math.min(1, (t - last) / 0.16));
  return z;
};
const Camera: React.FC<{ p: PinkyProps; children: React.ReactNode }> = ({ p, children }) => {
  const { t } = useT();
  const z = zoomAt(p, t);
  return <AbsoluteFill style={{ transform: `scale(${z})`, transformOrigin: "50% 40%" }}>{children}</AbsoluteFill>;
};

// destello blanco suave en los cambios de escena (como el "dip to white" de las referencias)
const Flash: React.FC<{ at: number[] }> = ({ at }) => {
  const { t } = useT();
  let o = 0;
  for (const c of at) {
    const d = t - c;
    if (d > -0.08 && d < 0.3) o = Math.max(o, d < 0 ? 0.65 * (1 + d / 0.08) : 0.65 * (1 - d / 0.3));
  }
  return o > 0 ? <AbsoluteFill style={{ background: "white", opacity: o }} /> : null;
};

// palabra que se revela de izquierda a derecha
const Reveal: React.FC<{ t: number; at: number; style: React.CSSProperties; children: React.ReactNode }> = ({ t, at, style, children }) => {
  const r = wipe(t, at, 0.12);
  if (r <= 0) return <span style={{ ...style, opacity: 0 }}>{children}</span>;
  // recorte solo mientras se revela, con margen para la última letra y la sombra
  return <span style={{ ...style, paddingRight: 8, marginRight: -8, clipPath: r < 1 ? `inset(-40% ${(1 - r) * 108 - 8}% -40% -10%)` : undefined, opacity: Math.min(1, r * 2) }}>{children}</span>;
};

// ---------- subtítulos ----------
const pageCache = new WeakMap<Word[], [number, number][]>();
const pagesOf = (W: Word[]) => {
  if (pageCache.has(W)) return pageCache.get(W)!;
  const pages: [number, number][] = [];
  let s0 = 0;
  W.forEach(([, e, w], i) => {
    const nx = W[i + 1];
    if (/[.,:?¿!]$/.test(w) || !nx || nx[0] - e > 0.3 || i - s0 === 2) { pages.push([s0, i + 1]); s0 = i + 1; }
  });
  pageCache.set(W, pages);
  return pages;
};
// página de subtítulos activa en t -> [primera palabra, última+1, inicio, fin]
const pageAt = (W: Word[], t: number): [number, number, number, number] | null => {
  const pages = pagesOf(W);
  for (let i = 0; i < pages.length; i++) {
    const [a, b] = pages[i];
    const t0 = W[a][0] - 0.02, t1 = Math.min(W[b - 1][1] + 0.25, i + 1 < pages.length ? W[pages[i + 1][0]][0] - 0.02 : 999);
    if (t >= t0 && t < t1) return [a, b, t0, t1];
  }
  return null;
};
const isEmPage = (p: PinkyProps, a: number, b: number) => {
  const em = new Set((p.emph ?? []).map(bare));
  return p.words.slice(a, b).some(([, , w]) => em.has(bare(w)));
};

const Captions: React.FC<{ p: PinkyProps; y: number }> = ({ p, y }) => {
  const { t, frame } = useT();
  const W = p.words;
  const pg = pageAt(W, t);
  if (!pg) return null;
  const [a, b] = pg;
  const ws = W.slice(a, b);
  const hl = new Set((p.highlight ?? []).map(bare));
  const em = new Set((p.emph ?? []).map(bare));
  const isEm = ws.some(([, , w]) => em.has(bare(w)));
  const isHl = !isEm && ws.some(([, , w]) => hl.has(bare(w)));
  const bar = wipe(t, W[a][0], 0.22);
  if (isEm) {
    // línea pequeña blanca + palabra fuerte grande amarilla con brillo (debajo), como "PARA / REVENDER"
    // orden de las referencias: palabras antes (arriba, chicas) / palabra fuerte (grande) / palabras después (abajo, chicas)
    const iBig = ws.findIndex(([, , w]) => em.has(bare(w)));
    const iLast = ws.length - 1 - [...ws].reverse().findIndex(([, , w]) => em.has(bare(w)));
    const small = ws.slice(0, iBig);
    const big = ws.slice(iBig, iLast + 1);
    const after = ws.slice(iLast + 1);
    return (
      <div style={{ position: "absolute", top: y - 60, left: 0, right: 0, display: "flex", flexDirection: "column", alignItems: "center" }}>
        <div style={{ display: "flex", gap: 14, minHeight: 50 }}>
          {small.map(([s, , w], k) => <Reveal key={k} t={t} at={s} style={{ ...txt(50), textShadow: SHADOW }}>{fmt(w)}</Reveal>)}
        </div>
        <div style={{ display: "flex", gap: 22, marginTop: -4 }}>
          {big.map(([s, , w], k) => {
            const q = sp(frame, 30, s, 10);
            return <Reveal key={k} t={t} at={s} style={{ ...txt(big.length > 1 ? 118 : 150, YG), display: "inline-block", transform: `scale(${0.85 + 0.15 * q})`,
              textShadow: "0 0 14px rgba(255,232,26,0.95), 0 0 34px rgba(255,214,0,0.6), 0 4px 8px rgba(0,0,0,0.5)" }}>{fmt(w)}</Reveal>;
          })}
        </div>
        {after.length > 0 && (
          <div style={{ display: "flex", gap: 14, marginTop: -6 }}>
            {after.map(([s, , w], k) => <Reveal key={k} t={t} at={s} style={{ ...txt(50), textShadow: SHADOW }}>{fmt(w)}</Reveal>)}
          </div>
        )}
      </div>
    );
  }
  return (
    <div style={{ position: "absolute", top: y - 38, left: 0, right: 0, display: "flex", justifyContent: "center" }}>
      <div style={{ position: "relative", padding: isHl ? "4px 22px 2px" : 0 }}>
        {isHl && <div style={{ position: "absolute", inset: 0, background: Y, clipPath: `inset(0 ${(1 - bar) * 100}% 0 0)`, opacity: Math.min(1, bar * 1.6) }} />}
        <div style={{ position: "relative", display: "flex", gap: 16 }}>
          {ws.map(([s, , w], k) => <Reveal key={k} t={t} at={s} style={{ ...txt(62), textShadow: SHADOW }}>{fmt(w)}</Reveal>)}
        </div>
      </div>
    </div>
  );
};

// ---------- lista apilada en barras amarillas del mismo ancho (ocupa el lugar del subtítulo) ----------
const Stack: React.FC<{ o: Extract<Overlay, { type: "stack" }>; y: number }> = ({ o, y }) => {
  const { t } = useT();
  const alive = life(t, o.items[0][0], o.until);
  if (alive <= 0) return null;
  const longest = Math.max(...o.items.map(([, l]) => l.length));
  const fs = longest > 16 ? 54 : 62;
  const w = Math.min(980, Math.max(440, longest * fs * 0.72 + 70));
  return (
    <div style={{ position: "absolute", top: y - 44, left: 0, right: 0, display: "flex", flexDirection: "column", alignItems: "center", gap: 8, opacity: alive }}>
      {o.items.map(([at, label], k) => {
        const r = wipe(t, at, 0.22);
        if (r <= 0) return <div key={k} style={{ height: fs + 18 }} />;
        return (
          <div key={k} style={{ position: "relative", width: w, height: fs + 18, display: "flex", alignItems: "center", justifyContent: "center" }}>
            <div style={{ position: "absolute", inset: 0, background: Y, clipPath: `inset(0 ${(1 - r) * 100}% 0 0)`, opacity: Math.min(1, r * 1.5) }} />
            <Reveal t={t} at={at + 0.04} style={{ ...txt(fs), position: "relative", textShadow: SHADOW }}>{label}</Reveal>
          </div>
        );
      })}
    </div>
  );
};

// ---------- precio: píldora gris translúcida + número verde neón + flecha que sube ----------
const Price: React.FC<{ o: Extract<Overlay, { type: "price" }>; y: number }> = ({ o, y }) => {
  const { t, frame, fps } = useT();
  const a = life(t, o.at, o.until);
  if (a <= 0) return null;
  const q = sp(frame, fps, o.at, 11);
  const draw = interpolate(t, [o.at + 0.05, o.at + 0.45], [0, 1], { ...clamp, easing: Easing.out(Easing.quad) });
  const flick = 0.85 + 0.15 * Math.sin(t * 23) * Math.sin(t * 7);
  const W = 590, H = 150, top = y + 52;
  return (
    <div style={{ position: "absolute", left: 0, right: 0, top, height: H, opacity: a }}>
      <div style={{ position: "absolute", left: (1080 - W) / 2, width: W, height: H, borderRadius: H / 2, background: "rgba(228,228,228,0.80)",
        boxShadow: "0 10px 28px rgba(0,0,0,0.35)", transform: `scale(${0.7 + 0.3 * q})`, display: "flex", alignItems: "center", justifyContent: "center" }}>
        <span style={{ ...txt(112, "#d8ffd2"), letterSpacing: -3, textShadow: `0 0 6px ${NEON}, 0 0 18px ${NEON}, 0 0 36px rgba(61,255,61,${0.7 * flick})` }}>{o.value}</span>
      </div>
      <svg width="1080" height="420" viewBox="0 0 1080 420" style={{ position: "absolute", left: 0, top: 40, overflow: "visible" }}>
        <path d="M372 270 L404 170 L428 190 L478 70" stroke="#caffc4" strokeWidth="9" fill="none" strokeLinecap="round" strokeLinejoin="round"
          pathLength={1} strokeDasharray={1} strokeDashoffset={1 - draw} style={{ filter: `drop-shadow(0 0 6px ${NEON}) drop-shadow(0 0 14px ${NEON})` }} />
        <path d="M452 78 L480 66 L488 96" stroke="#caffc4" strokeWidth="9" fill="none" strokeLinecap="round" strokeLinejoin="round" opacity={draw > 0.97 ? 1 : 0}
          style={{ filter: `drop-shadow(0 0 6px ${NEON})` }} />
      </svg>
    </div>
  );
};

// ---------- dinero: recuadro de vidrio + fajo de billetes (imagen del cliente) + flecha en zigzag ----------
const Money: React.FC<{ o: Extract<Overlay, { type: "money" }>; y: number }> = ({ o, y }) => {
  const { t, frame, fps } = useT();
  const a = life(t, o.at, o.until);
  if (a <= 0) return null;
  const q = sp(frame, fps, o.at, 11);
  const draw = interpolate(t, [o.at + 0.15, o.at + 0.65], [0, 1], { ...clamp, easing: Easing.out(Easing.quad) });
  const head = spring({ frame: frame - (o.at + 0.6) * fps, fps, config: { damping: 9, stiffness: 220, mass: 0.5 } });
  // recuadro de vidrio con los billetes a la izquierda; flecha de crecimiento a la derecha, sin encimarse
  const W = 470, H = 330, left = 110, top = y + 150;   // debajo de la palabra grande del subtítulo
  const x0 = left + W + 40, yb = top + H - 10, yt = top + 30;
  const pts: [number, number][] = [[x0, yb], [x0 + 80, yb - 105], [x0 + 140, yb - 60], [x0 + 300, yt + 18]];
  const [ex, ey] = pts[3], [px, py] = pts[2];
  const ang = Math.atan2(ey - py, ex - px), L = 58, Wd = 30;
  const tip = [ex + Math.cos(ang) * 26, ey + Math.sin(ang) * 26];
  const b1 = [tip[0] - Math.cos(ang) * L + Math.sin(ang) * Wd, tip[1] - Math.sin(ang) * L - Math.cos(ang) * Wd];
  const b2 = [tip[0] - Math.cos(ang) * L - Math.sin(ang) * Wd, tip[1] - Math.sin(ang) * L + Math.cos(ang) * Wd];
  const glow = `drop-shadow(0 0 6px ${NEON}) drop-shadow(0 0 16px ${NEON})`;
  return (
    <div style={{ position: "absolute", inset: 0, opacity: a }}>
      <div style={{ position: "absolute", left, top, width: W, height: H, borderRadius: 34, background: "rgba(255,255,255,0.20)", border: "3px solid rgba(255,255,255,0.6)",
        backdropFilter: "blur(5px)", boxShadow: "0 12px 30px rgba(0,0,0,0.3)", transform: `scale(${0.7 + 0.3 * q})`, display: "flex", alignItems: "center", justifyContent: "center" }}>
        <Img src={staticFile("pinky/icons/money_bills.png")} style={{ width: 400, height: 400, objectFit: "contain", transform: `rotate(${-4 + 3 * Math.sin(t * 2)}deg)` }} />
      </div>
      <svg width="1080" height="1920" viewBox="0 0 1080 1920" style={{ position: "absolute", inset: 0, overflow: "visible" }}>
        <path d={`M${pts.map((p) => p.join(" ")).join(" L")}`} stroke="#caffc4" strokeWidth="16" fill="none" strokeLinecap="round" strokeLinejoin="round"
          pathLength={1} strokeDasharray={1} strokeDashoffset={1 - draw} style={{ filter: glow }} />
        {draw > 0.95 && <polygon points={`${tip[0]},${tip[1]} ${b1[0]},${b1[1]} ${b2[0]},${b2[1]}`} fill="#caffc4" strokeLinejoin="round"
          style={{ filter: glow, transformOrigin: `${ex}px ${ey}px`, transform: `scale(${head})` }} />}
      </svg>
    </div>
  );
};

// ---------- URL que se teclea dentro de una barra amarilla ----------
const Url: React.FC<{ o: Extract<Overlay, { type: "url" }>; y: number }> = ({ o, y }) => {
  const { t } = useT();
  const a = life(t, o.at, o.until);
  if (a <= 0) return null;
  const full = `https://${o.text}/`;
  const bar = wipe(t, o.at, 0.2);
  const n = Math.floor(interpolate(t, [o.at + 0.15, o.at + 1.2], [0, full.length], clamp));
  return (
    <div style={{ position: "absolute", top: y + 50, left: 0, right: 0, display: "flex", justifyContent: "center", opacity: a }}>
      <div style={{ position: "relative", width: 880, height: 78, display: "flex", alignItems: "center", paddingLeft: 26 }}>
        <div style={{ position: "absolute", inset: 0, background: Y, clipPath: `inset(0 ${(1 - bar) * 100}% 0 0)` }} />
        <span style={{ position: "relative", fontFamily: FONT, fontWeight: 800, fontSize: 44, letterSpacing: -1.5, color: "white", textShadow: SHADOW, whiteSpace: "nowrap" }}>
          {full.slice(0, n)}
        </span>
      </div>
    </div>
  );
};

// ---------- globo satelital que se acerca a México (textura Natural Earth II, bandera recortada a México) ----------
const LAND = feature(world as never, (world as { objects: { countries: unknown } }).objects.countries as never) as unknown as { features: { id: string }[] };
const MEX = LAND.features.find((f) => f.id === "484")! as unknown as GeoPermissibleObjects;
const TEX = { lon0: -170, lon1: -20, lat0: 90, lat1: -15 };
let texData: ImageData | null = null;
const useTexture = (src: string) => {
  const [ready, setReady] = useState(!!texData);
  const [handle] = useState(() => (texData ? null : delayRender("earth texture")));
  useEffect(() => {
    if (texData) return;
    const img = new Image();
    img.onload = () => {
      const c = document.createElement("canvas"); c.width = img.width; c.height = img.height;
      const g = c.getContext("2d")!; g.drawImage(img, 0, 0); texData = g.getImageData(0, 0, img.width, img.height);
      setReady(true); if (handle !== null) continueRender(handle);
    };
    img.src = src;
  }, [src, handle]);
  return ready;
};
const GW = 540, GH = 960;
const Globe: React.FC<{ o: Extract<Overlay, { type: "globe" }> }> = ({ o }) => {
  const { t } = useT();
  const ready = useTexture(staticFile("pinky/earth.jpg"));
  const ref = useRef<HTMLCanvasElement>(null);
  const a = life(t, o.at, o.until);
  const q = interpolate(t, [o.at, o.until], [0, 1], { ...clamp, easing: Easing.inOut(Easing.quad) });
  const lon0 = -97 - 5 * q, lat0 = 36 - 12.5 * q, R = 430 + 560 * q * q;
  useEffect(() => {
    if (!ready || !ref.current || a <= 0 || !texData) return;
    const g = ref.current.getContext("2d")!;
    const out = g.createImageData(GW, GH);
    const d = out.data, src = texData.data, TW = texData.width, TH = texData.height;
    const p0 = (lat0 * Math.PI) / 180, sp0 = Math.sin(p0), cp0 = Math.cos(p0);
    for (let y = 0; y < GH; y++) {
      const py = -(y - GH * 0.46) / R;
      for (let x = 0; x < GW; x++) {
        const px = (x - GW / 2) / R, rho = Math.sqrt(px * px + py * py), i = (y * GW + x) * 4;
        if (rho >= 1) { d[i] = 2; d[i + 1] = 4; d[i + 2] = 8; d[i + 3] = 255; continue; }
        const c = Math.asin(rho), sc = Math.sin(c), cc = Math.cos(c);
        const lat = rho === 0 ? lat0 : (Math.asin(cc * sp0 + (py * sc * cp0) / rho) * 180) / Math.PI;
        const lon = lon0 + (Math.atan2(px * sc, rho * cp0 * cc - py * sp0 * sc) * 180) / Math.PI;
        const u = Math.min(TW - 1, Math.max(0, Math.round(((lon - TEX.lon0) / (TEX.lon1 - TEX.lon0)) * TW)));
        const v = Math.min(TH - 1, Math.max(0, Math.round(((TEX.lat0 - lat) / (TEX.lat0 - TEX.lat1)) * TH)));
        const j = (v * TW + u) * 4, shade = 0.55 + 0.45 * cc; // limb darkening
        d[i] = src[j] * shade; d[i + 1] = src[j + 1] * shade; d[i + 2] = src[j + 2] * shade; d[i + 3] = 255;
      }
    }
    g.putImageData(out, 0, 0);
  });
  if (a <= 0) return null;
  const proj = geoOrthographic().translate([GW / 2, GH * 0.46]).scale(R).rotate([-lon0, -lat0]).clipAngle(90);
  const path = geoPath(proj);
  const mx = path(MEX) ?? "";
  const b = path.bounds(MEX);
  const flag = interpolate(q, [0.35, 0.7], [0, 1], clamp);
  return (
    <AbsoluteFill style={{ opacity: interpolate(t, [o.at, o.at + 0.15], [0, 1], clamp) * a, background: "black" }}>
      <canvas ref={ref} width={GW} height={GH} style={{ width: 1080, height: 1920, position: "absolute" }} />
      <svg width={1080} height={1920} viewBox={`0 0 ${GW} ${GH}`} style={{ position: "absolute" }}>
        <defs>
          <clipPath id="mx"><path d={mx} /></clipPath>
          <filter id="glow"><feGaussianBlur stdDeviation="2.5" result="b" /><feMerge><feMergeNode in="b" /><feMergeNode in="SourceGraphic" /></feMerge></filter>
        </defs>
        <g clipPath="url(#mx)" opacity={flag}>
          <image href={staticFile("pinky/mx.svg")} x={b[0][0]} y={b[0][1] - (b[1][1] - b[0][1]) * 0.05} width={b[1][0] - b[0][0]} height={(b[1][1] - b[0][1]) * 1.1} preserveAspectRatio="none" />
        </g>
        <path d={mx} fill="none" stroke="#ffb627" strokeWidth={1.6} opacity={flag} filter="url(#glow)" />
      </svg>
      {/* trama de puntos y viñeta oscura de las referencias */}
      <AbsoluteFill style={{ backgroundImage: "radial-gradient(rgba(0,0,0,0.28) 1.1px, transparent 1.6px)", backgroundSize: "7px 7px" }} />
      <AbsoluteFill style={{ background: "radial-gradient(ellipse 75% 55% at 50% 46%, rgba(0,0,0,0) 55%, rgba(0,0,0,0.85) 100%)" }} />
    </AbsoluteFill>
  );
};

// ---------- catálogo: página de la tienda en superficie curva que se desplaza ----------
const catImgs: Record<string, HTMLImageElement> = {};
const Catalog: React.FC<{ o: Extract<Overlay, { type: "catalog" }> }> = ({ o }) => {
  const { t } = useT();
  const ref = useRef<HTMLCanvasElement>(null);
  const [ready, setReady] = useState(!!catImgs[o.image]);
  const [handle] = useState(() => (catImgs[o.image] ? null : delayRender("catalog image")));
  useEffect(() => {
    if (catImgs[o.image]) return;
    const img = new Image();
    img.onload = () => { catImgs[o.image] = img; setReady(true); if (handle !== null) continueRender(handle); };
    img.src = staticFile(o.image);
  }, [o.image, handle]);
  const a = life(t, o.at, o.until);
  const scroll = interpolate(t, [o.at, o.until], [0, 1], { ...clamp, easing: Easing.inOut(Easing.sin) });
  useEffect(() => {
    const img = catImgs[o.image];
    if (!ready || !img || !ref.current || a <= 0) return;
    const g = ref.current.getContext("2d")!;
    g.fillStyle = "#0b0b0b"; g.fillRect(0, 0, 1080, 1920);
    const s = 1080 / img.width * 1.08;               // page a bit wider than the screen
    const pageH = 1920 / s;                           // source rows visible
    const y0 = 40 + scroll * Math.max(0, img.height - pageH - 80);
    const Rc = 1080 * 0.62;
    for (let x = 0; x < 1080; x += 2) {
      const xn = (x - 540) / Rc;
      const th = Math.asin(Math.max(-0.999, Math.min(0.999, xn)));
      const u = (th * Rc + 540) / 1080;               // arc length -> page column
      const sx = (u * 1080 * 1.08 - 43) / s;
      const bulge = 1.0 + 0.16 * Math.cos(th * 1.6);  // centre column taller: top/bottom edges curve
      const h = 1920 * bulge;
      g.drawImage(img, Math.max(0, Math.min(img.width - 1, sx)), y0, 1 / s * 2.2, pageH, x, (1920 - h) / 2 + 60, 2.2, h);
    }
    const sh = g.createLinearGradient(0, 0, 1080, 0);
    sh.addColorStop(0, "rgba(0,0,0,0.45)"); sh.addColorStop(0.18, "rgba(0,0,0,0)"); sh.addColorStop(0.82, "rgba(0,0,0,0)"); sh.addColorStop(1, "rgba(0,0,0,0.45)");
    g.fillStyle = sh; g.fillRect(0, 0, 1080, 1920);
  });
  if (a <= 0) return null;
  return (
    <AbsoluteFill style={{ opacity: interpolate(t, [o.at, o.at + 0.15], [0, 1], clamp) * a, background: "#0b0b0b" }}>
      <canvas ref={ref} width={1080} height={1920} />
    </AbsoluteFill>
  );
};

// ---------- presentador en círculo, encuadre que sigue la cara ----------
const PIP_D0 = 430, PIP_X = 760, PIP_Y = 480;
const Pip: React.FC<{ clip: string; b: { at: number; pip?: PipTrack }; D?: number; X?: number; Yc?: number; ring?: boolean; studio?: string; cutout?: string }> = ({ clip, b, D: PIP_D = PIP_D0, X = PIP_X, Yc = PIP_Y, ring, studio, cutout }) => {
  const { t, frame, fps } = useT();
  const tr = b.pip!;
  const k = Math.max(0, tr.findIndex(([tt]) => tt > t) - 1);
  const [t0, x0, y0, w0] = tr[k], [t1, x1, y1, w1] = tr[Math.min(tr.length - 1, k + 1)];
  const f = t1 > t0 ? Math.min(1, Math.max(0, (t - t0) / (t1 - t0))) : 0;
  const cx = x0 + (x1 - x0) * f, cy = y0 + (y1 - y0) * f, fw = w0 + (w1 - w0) * f;
  // escala: cara ~50 % del círculo, sin dejar huecos y con la cara siempre centrada
  const s = Math.max(PIP_D * 0.5 / fw, PIP_D / 720, (PIP_D / 2) / Math.max(1, Math.min(cx, 720 - cx)));
  const left = PIP_D / 2 - cx * s, top = PIP_D * 0.46 - cy * s;
  const q = sp(frame, fps, b.at, 12);
  return (
    <div style={{ position: "absolute", left: X - PIP_D / 2, top: Yc - PIP_D / 2, width: PIP_D, height: PIP_D, borderRadius: "50%", overflow: "hidden",
      boxShadow: ring ? "0 0 0 6px rgba(255,255,255,0.85), 0 0 0 12px rgba(214,36,143,0.55), 0 18px 40px rgba(0,0,0,0.45)" : "0 10px 30px rgba(0,0,0,0.45)", transform: `scale(${q})`, background: "#222" }}>
      {studio && cutout ? (
        <div style={{ position: "absolute", width: 720 * s, height: 1280 * s, left, top }}>
          <Img src={staticFile(studio)} style={{ position: "absolute", width: "100%", height: "100%", objectFit: "cover", filter: STUDIO_BG }} />
          <OffthreadVideo src={staticFile(cutout)} transparent muted style={{ position: "absolute", width: "100%", height: "100%", filter: PERSON_GRADE }} />
        </div>
      ) : <OffthreadVideo src={staticFile(clip)} muted style={{ position: "absolute", width: 720 * s, height: 1280 * s, left, top }} />}
    </div>
  );
};

// ---------- conteo de prendas: número grande "N/12" + la prenda equivalente de la tienda ----------
const Count: React.FC<{ o: Extract<Overlay, { type: "count" }> }> = ({ o }) => {
  const { t, frame, fps } = useT();
  if (t < o.at || t >= o.until) return null;
  const q = spring({ frame: frame - o.at * fps, fps, config: { damping: 10, stiffness: 200, mass: 0.6 } });
  const out = interpolate(t, [o.until - 0.15, o.until], [1, 0], clamp);
  const bar = wipe(t, o.at + 0.12, 0.2);
  return (
    <>
      <div style={{ position: "absolute", left: 60, top: 190, display: "flex", alignItems: "baseline", opacity: out, transform: `scale(${0.6 + 0.4 * q})`, transformOrigin: "left top" }}>
        <span style={{ ...txt(220, YG), letterSpacing: -10, textShadow: "0 0 18px rgba(255,232,26,0.95), 0 0 44px rgba(255,214,0,0.6), 0 6px 10px rgba(0,0,0,0.5)" }}>{o.n}</span>
        <span style={{ ...txt(76), marginLeft: 6, textShadow: SHADOW }}>/{o.total}</span>
      </div>
      <div style={{ position: "absolute", left: 66, top: 420, opacity: out * Math.min(1, q * 1.5) }}>
        <span style={{ ...txt(44), textShadow: SHADOW }}>PRENDAS</span>
      </div>
      <div style={{ position: "absolute", right: 56, top: 170, width: 410, opacity: out, transform: `translateX(${(1 - q) * 160}px) scale(${0.8 + 0.2 * q})`, transformOrigin: "right top" }}>
        <div style={{ width: 410, height: 540, borderRadius: 26, overflow: "hidden", background: "#eee", border: "5px solid white", boxShadow: "0 16px 36px rgba(0,0,0,0.45)" }}>
          <Img src={staticFile(o.image)} style={{ width: "100%", height: "100%", objectFit: "cover", objectPosition: "50% 20%" }} />
        </div>
        <div style={{ position: "relative", marginTop: 12, height: 64, display: "flex", alignItems: "center", justifyContent: "center" }}>
          <div style={{ position: "absolute", inset: 0, background: Y, clipPath: `inset(0 ${(1 - bar) * 100}% 0 0)` }} />
          <span style={{ ...txt(44), position: "relative", textShadow: SHADOW, opacity: bar }}>{o.label}</span>
        </div>
      </div>
    </>
  );
};
const CountGrid: React.FC<{ o: Extract<Overlay, { type: "countgrid" }> }> = ({ o }) => {
  const { t, frame, fps } = useT();
  if (t < o.at || t >= o.until) return null;
  const out = interpolate(t, [o.until - 0.15, o.until], [1, 0], clamp);
  const cw = 196, ch = 250, gap = 12, cols = 4, x0 = (1080 - (cols * cw + (cols - 1) * gap)) / 2, y0 = 100;   // termina antes del subtítulo
  return (
    <div style={{ position: "absolute", inset: 0, opacity: out }}>
      {o.images.map((im, i) => {
        const q = spring({ frame: frame - (o.at + i * 0.06) * fps, fps, config: { damping: 11, stiffness: 220, mass: 0.5 } });
        if (q <= 0.001) return null;
        return (
          <div key={i} style={{ position: "absolute", left: x0 + (i % cols) * (cw + gap), top: y0 + Math.floor(i / cols) * (ch + gap), width: cw, height: ch, borderRadius: 18, overflow: "hidden",
            border: "4px solid white", boxShadow: "0 10px 24px rgba(0,0,0,0.45)", background: "#eee", transform: `scale(${q}) rotate(${(i % 2 ? 2 : -2) * (1 - q)}deg)` }}>
            <Img src={staticFile(im)} style={{ width: "100%", height: "100%", objectFit: "cover", objectPosition: "50% 20%" }} />
          </div>
        );
      })}
    </div>
  );
};

// ---------- colocación según la cara: el subtítulo (y su widget) nunca tapa la cara ----------
type Box = { top: number; bottom: number; left: number; right: number; cx: number; cy: number; w: number };
const presenterVisible = (p: PinkyProps, t: number) =>
  !(p.broll ?? []).some((b) => t >= b.at && t < b.until) &&
  !(p.overlays ?? []).some((o) => (o.type === "globe" || o.type === "catalog" || o.type === "phone") && t >= o.at && t < o.until);
// zona protegida de la cara (del pelo a la barbilla) en coordenadas de salida, unida sobre [t0, t1]
const faceZone = (p: PinkyProps, t0: number, t1: number): Box | null => {
  let box: Box | null = null;
  for (const [ft, cx, cy, w] of p.faces ?? []) {
    if (ft < t0 - 0.2 || ft > t1 + 0.2 || !presenterVisible(p, ft)) continue;
    const z = zoomAt(p, ft), X = (x: number) => 540 + (x * 1.5 - 540) * z, Yo = (y: number) => 768 + (y * 1.5 - 768) * z;
    const b = { top: Yo(cy - 0.85 * w), bottom: Yo(cy + 0.75 * w), left: X(cx - 0.75 * w), right: X(cx + 0.75 * w), cx: X(cx), cy: Yo(cy), w: w * 1.5 * z };
    box = box ? { top: Math.min(box.top, b.top), bottom: Math.max(box.bottom, b.bottom), left: Math.min(box.left, b.left), right: Math.max(box.right, b.right), cx: (box.cx + b.cx) / 2, cy: (box.cy + b.cy) / 2, w: Math.max(box.w, b.w) } : b;
  }
  return box;
};
// y del bloque [y+up, y+down]: en el pecho si no toca la cara; si la toca, arriba de la cabeza (o debajo de la barbilla)
const placeY = (p: PinkyProps, t0: number, t1: number, up: number, down: number) => {
  const pref = p.captionY ?? 1000;
  const zones: { top: number; bottom: number }[] = [];
  const f = faceZone(p, t0, t1);
  if (f) zones.push(f);
  // el círculo del presentador sobre B-roll también es obstáculo
  if ((p.broll ?? []).some((b) => b.pip && b.at < t1 && b.until > t0)) zones.push({ top: PIP_Y - PIP_D0 / 2 - 20, bottom: PIP_Y + PIP_D0 / 2 + 20 });
  if (!zones.length) return pref;
  const overlap = (y: number) => zones.reduce((acc, z) => acc + Math.max(0, Math.min(y + down, z.bottom) - Math.max(y + up, z.top)), 0);
  const top = Math.min(...zones.map((z) => z.top)), bottom = Math.max(...zones.map((z) => z.bottom));
  const clampY = (y: number) => Math.min(1720 - down, Math.max(150 - up, y));
  const cands = [pref, ...zones.map((z) => z.top - 30 - down), ...zones.map((z) => z.bottom + 30 - up), top - 30 - down, bottom + 30 - up].map(clampY);
  let best = cands[0];
  for (const c of cands) if (overlap(c) < overlap(best) - 1) best = c;
  return best;
};
const blockOf = (o: Overlay): [number, number] => {
  switch (o.type) {
    case "price": return [-80, 330];
    case "money": return [-80, 500];
    case "url": return [-80, 140];
    case "stack": return [-50, o.items.length * 88 - 30];
    default: return [-80, 60];
  }
};
const widgetSpan = (o: Overlay): [number, number] => o.type === "stack" ? [o.items[0][0], o.until] : [(o as { at: number }).at, (o as { until: number }).until];

// ---------- íconos tipo sticker junto a la cabeza ----------
const STICKER = "drop-shadow(5px 0 0 white) drop-shadow(-5px 0 0 white) drop-shadow(0 5px 0 white) drop-shadow(0 -5px 0 white) drop-shadow(0 14px 18px rgba(0,0,0,0.45))";
const Icon: React.FC<{ o: Extract<Overlay, { type: "icon" }>; p: PinkyProps; k: number; avoid: [number, number] }> = ({ o, p, k, avoid }) => {
  const { t, frame, fps } = useT();
  if (t < o.at || t >= o.until) return null;
  const q = spring({ frame: frame - o.at * fps, fps, config: { damping: 9, stiffness: 190, mass: 0.7 } });
  const out = interpolate(t, [o.until - 0.14, o.until], [1, 0], clamp);
  const f = faceZone(p, o.at, o.until);
  const S = 270;
  let x: number, y: number;
  if (o.x !== undefined && o.y !== undefined) { x = o.x; y = o.y; }
  else if (f) {
    const leftRoom = f.left, rightRoom = 1080 - f.right;
    const right = rightRoom >= leftRoom ? true : false;
    x = right ? Math.min(1080 - S - 30, f.right + 10) : Math.max(30, f.left - S - 10);
    y = Math.max(140, f.cy - S * 0.55);
  } else { x = k % 2 ? 90 : 1080 - S - 90; y = 300; }
  // que no choque con el bloque del subtítulo
  if (y + S > avoid[0] && y < avoid[1]) y = avoid[0] - S - 20 > 120 ? avoid[0] - S - 20 : avoid[1] + 20;
  const rot = (k % 2 ? 8 : -8) + 3 * Math.sin(t * 3 + k);
  const isPhoto = o.src.endsWith(".png");
  return (
    <Img src={staticFile(o.src)} style={{ position: "absolute", left: x, top: y + 6 * Math.sin(t * 4 + k), width: S, height: S, objectFit: "contain",
      transform: `scale(${q * out}) rotate(${rot}deg)`, filter: isPhoto ? "drop-shadow(0 14px 18px rgba(0,0,0,0.45))" : STICKER }} />
  );
};

export const PinkyAd: React.FC<PinkyProps> = (p) => {
  if (p.look === "pro") return <PinkyPro {...p} />;
  return <PinkyClassic {...p} />;
};
const PinkyClassic: React.FC<PinkyProps> = (p) => {
  const { t } = useT();
  const br = (p.broll ?? []).find((b) => t >= b.at && t < b.until);
  const stackOn = (p.overlays ?? []).some((o) => o.type === "stack" && t >= o.items[0][0] && t < o.until);
  const widgets = (p.overlays ?? []).filter((o) => ["price", "money", "url", "stack"].includes(o.type));
  const wy = widgets.map((o) => { const [u, d] = blockOf(o); const [a, b] = widgetSpan(o); return placeY(p, a, b, u, d); });
  const activeW = widgets.findIndex((o) => { const [a, b] = widgetSpan(o); return t >= a && t < b; });
  const pg = pageAt(p.words, t);
  const em = pg ? isEmPage(p, pg[0], pg[1]) : false;
  const y = activeW >= 0 ? wy[activeW] : pg ? placeY(p, pg[2], pg[3], em ? -80 : -50, em ? 140 : 60) : p.captionY ?? 1000;
  const avoid: [number, number] = activeW >= 0 ? [wy[activeW] + blockOf(widgets[activeW])[0], wy[activeW] + blockOf(widgets[activeW])[1]] : [y - 80, y + (em ? 140 : 60)];
  return (
    <AbsoluteFill style={{ background: "black" }}>
      <Camera p={p}>
        <OffthreadVideo src={staticFile(p.clip)} style={{ width: "100%", height: "100%" }} />
        {(p.broll ?? []).map((b, i) => (t >= b.at && t < b.until ? (
          <AbsoluteFill key={i}>
            <OffthreadVideo src={staticFile(b.src)} startFrom={Math.round((b.from ?? 0) * 30)} muted style={{ width: "100%", height: "100%", objectFit: "cover" }} />
          </AbsoluteFill>
        ) : null))}
      </Camera>
      {br?.pip && <Pip clip={p.clip} b={br} />}
      {(p.overlays ?? []).map((o, i) => o.type === "globe" ? <Globe key={i} o={o} /> : o.type === "catalog" ? <Catalog key={i} o={o} /> : null)}
      {/* degradado negro inferior, como en las referencias */}
      <AbsoluteFill style={{ background: "linear-gradient(to bottom, rgba(0,0,0,0) 52%, rgba(0,0,0,0.55) 72%, rgba(0,0,0,0.96) 90%)" }} />
      {(p.overlays ?? []).map((o, i) => {
        switch (o.type) {
          case "stack": return <Stack key={i} o={o} y={wy[widgets.indexOf(o)]} />;
          case "price": return <Price key={i} o={o} y={wy[widgets.indexOf(o)]} />;
          case "money": return <Money key={i} o={o} y={wy[widgets.indexOf(o)]} />;
          case "url": return <Url key={i} o={o} y={wy[widgets.indexOf(o)]} />;
          case "icon": return <Icon key={i} o={o} p={p} k={i} avoid={avoid} />;
          case "count": return <Count key={i} o={o} />;
          case "countgrid": return <CountGrid key={i} o={o} />;
          default: return null;
        }
      })}
      {!stackOn && <Captions p={p} y={y} />}
      <Flash at={p.flashes ?? []} />
    </AbsoluteFill>
  );
};

// ====================== LOOK "PRO" (serie dic 2026, v2) ======================
// Pedido del cliente: subtítulos más profesionales y bien ubicados, widgets flotantes que combinen con la presentadora
// (blusa lila/rosa, pared crema) y con el rosa de la marca (#d6248f, botón de la tienda), la tienda deslizándose dentro
// de un teléfono, y la palabra fuerte detrás de la persona (matte.py).
const PINK = "#d6248f", PINK2 = "#ff5cb3", BLUSH = "#ffc4e4";
const PGRAD = `linear-gradient(135deg, ${PINK2} 0%, ${PINK} 100%)`;
const GLASS: React.CSSProperties = {
  background: "linear-gradient(140deg, rgba(255,255,255,0.34) 0%, rgba(255,205,232,0.16) 100%)",
  border: "1.5px solid rgba(255,255,255,0.6)", backdropFilter: "blur(18px) saturate(1.35)",
  boxShadow: "0 20px 44px rgba(70,0,45,0.32), inset 0 1px 0 rgba(255,255,255,0.7)",
};
const ptxt = (size: number, color = "white", weight = 800): React.CSSProperties => ({
  fontFamily: FONT, fontWeight: weight, fontSize: size, color, textTransform: "uppercase", letterSpacing: -size * 0.02, lineHeight: 1.08, whiteSpace: "nowrap",
});
// íconos de línea propios (24x24)
const ICONS: Record<string, string> = {
  tag: "M20.6 13.4 13.4 20.6a2 2 0 0 1-2.8 0L3 13V3h10l7.6 7.6a2 2 0 0 1 0 2.8Z M7.5 7.5h.01",
  hanger: "M12 6.5a2 2 0 1 1 2 2c-1 .4-2 1-2 2v.8 M12 11.3 3.2 17.6a1 1 0 0 0 .6 1.8h16.4a1 1 0 0 0 .6-1.8L12 11.3",
  truck: "M2 6h12v10H2z M14 9h4l3.5 3.5V16H14 M6.5 19a1.8 1.8 0 1 0 0-3.6 1.8 1.8 0 0 0 0 3.6 M17.5 19a1.8 1.8 0 1 0 0-3.6 1.8 1.8 0 0 0 0 3.6",
  home: "M3 11 12 4l9 7 M5 9.5V20h14V9.5 M10 20v-6h4v6",
  phone: "M8 2h8a2 2 0 0 1 2 2v16a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2Z M11 18.5h2",
  trend: "M3 17l6-6 4 4 8-8 M15 7h6v6",
  box: "M21 8 12 3 3 8v8l9 5 9-5Z M3 8l9 5 9-5 M12 13v8",
  factory: "M2 20V9l6 4V9l6 4V5h6v15Z M2 20h20 M17 9v2 M17 14v2",
  users: "M15 20v-1a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v1 M8.5 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8 M22 20v-1a4 4 0 0 0-3-3.9 M15.5 3.2a4 4 0 0 1 0 7.6",
  chat: "M21 12a8 8 0 0 1-11.6 7.1L3 21l1.9-6.4A8 8 0 1 1 21 12Z",
  camera: "M3 8h3.5l2-3h7l2 3H21v12H3z M12 17a3.5 3.5 0 1 0 0-7 3.5 3.5 0 0 0 0 7",
  check: "M5 12.5l4.5 4.5L19 7.5",
  ruler: "M3 17 17 3l4 4L7 21Z M7.5 12.5l2 2 M10.5 9.5l2 2 M13.5 6.5l2 2",
  cart: "M2.5 4h2.5l2.4 11h11.1L21 7.5H6.2 M9 20.5a1.2 1.2 0 1 0 0-2.4 1.2 1.2 0 0 0 0 2.4 M18 20.5a1.2 1.2 0 1 0 0-2.4 1.2 1.2 0 0 0 0 2.4",
  sparkle: "M12 3l1.9 5.1L19 10l-5.1 1.9L12 17l-1.9-5.1L5 10l5.1-1.9Z M19 16l.7 1.8 1.8.7-1.8.7L19 21l-.7-1.8-1.8-.7 1.8-.7Z",
  money: "M2 6.5h20v11H2z M12 15a3 3 0 1 0 0-6 3 3 0 0 0 0 6 M5.5 9.5v5 M18.5 9.5v5",
  heart: "M12 20s-7.5-4.6-9.3-9.2C1.5 7.5 3.7 4.5 7 4.5c2 0 3.4 1.1 5 3 1.6-1.9 3-3 5-3 3.3 0 5.5 3 4.3 6.3C19.5 15.4 12 20 12 20Z",
  search: "M10.5 18a7.5 7.5 0 1 0 0-15 7.5 7.5 0 0 0 0 15 M21 21l-5.2-5.2",
};
const Ico: React.FC<{ name: string; size: number; color?: string; stroke?: number }> = ({ name, size, color = "white", stroke = 2.1 }) => (
  <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke={color} strokeWidth={stroke} strokeLinecap="round" strokeLinejoin="round">
    {(ICONS[name] ?? ICONS.sparkle).split(" M").map((d, i) => <path key={i} d={i ? "M" + d : d} />)}
  </svg>
);
const Chip: React.FC<{ icon: string; size: number }> = ({ icon, size }) => (
  <div style={{ width: size, height: size, borderRadius: size / 2, background: PGRAD, display: "flex", alignItems: "center", justifyContent: "center", flexShrink: 0,
    boxShadow: "0 6px 16px rgba(214,36,143,0.45), inset 0 1px 0 rgba(255,255,255,0.5)" }}>
    <Ico name={icon} size={size * 0.54} />
  </div>
);
const enter = (frame: number, fps: number, at: number) => spring({ frame: frame - at * fps, fps, config: { damping: 15, stiffness: 160, mass: 0.7 } });

// ---------- subtítulos pro: aparición suave por palabra, palabra activa en rosa claro, palabras clave en píldora rosa ----------
const ProCaptions: React.FC<{ p: PinkyProps; y: number }> = ({ p, y }) => {
  const { t, frame, fps } = useT();
  const W = p.words;
  const pg = pageAt(W, t);
  if (!pg) return null;
  const [a, b] = pg;
  const ws = W.slice(a, b);
  const key = new Set([...(p.highlight ?? []), ...(p.emph ?? [])].map(bare));
  const n = ws.reduce((k, [, , w]) => k + fmt(w).length, 0);
  const fs = n > 22 ? 84 : n > 16 ? 94 : 104;
  const p0 = pg[2];
  const serif: React.CSSProperties = { fontFamily: SERIF, fontWeight: 900, fontVariationSettings: '"SOFT" 100, "WONK" 0, "opsz" 144', letterSpacing: -fs * 0.03,
    color: "white", WebkitTextStroke: `${fs * 0.1}px rgba(58,8,38,0.9)`, paintOrder: "stroke fill", textShadow: "0 6px 18px rgba(40,0,25,0.45)" };
  const script: React.CSSProperties = { fontFamily: SCRIPT, fontWeight: 400, color: PINK2, WebkitTextStroke: `${fs * 0.13}px white`, paintOrder: "stroke fill",
    textShadow: "0 8px 22px rgba(120,0,70,0.45)", letterSpacing: 0 };
  return (
    <div style={{ position: "absolute", top: y - 110, left: 0, right: 0, height: 220, display: "flex", justifyContent: "center", alignItems: "center",
      opacity: interpolate(t, [p0, p0 + 0.08], [0, 1], clamp) }}>
      <div style={{ maxWidth: 980, display: "flex", flexWrap: "wrap", justifyContent: "center", alignItems: "baseline", columnGap: fs * 0.3, rowGap: 0 }}>
        {ws.map(([s, e, w], k) => {
          const ap = interpolate(t, [p0 + k * 0.03, p0 + k * 0.03 + 0.14], [0, 1], { ...clamp, easing: Easing.out(Easing.cubic) });
          const said = t >= s - 0.03;
          const nx = ws[k + 1]?.[0] ?? e + 0.25;
          const active = t >= s - 0.02 && t < Math.max(e, nx - 0.02);
          const isKey = key.has(bare(w));
          const txt = fmt(w).toLowerCase();
          if (isKey) {
            const q = said ? enter(frame, fps, s - 0.04) : 0;
            return (
              <span key={k} style={{ display: "inline-block", fontSize: fs * 1.32, lineHeight: 1.25, opacity: Math.max(ap * 0.5, q), padding: "0 6px",
                transform: `rotate(-4deg) translateY(${fs * 0.06}px) scale(${0.6 + 0.4 * q})`, transformOrigin: "50% 70%", ...script }}>{txt}</span>
            );
          }
          return (
            <span key={k} style={{ display: "inline-block", fontSize: fs, lineHeight: 1.12, ...serif, opacity: ap * (said ? 1 : 0.8),
              transform: `translateY(${(1 - ap) * 16}px) scale(${active ? 1.07 : 1})`, filter: ap < 1 ? `blur(${(1 - ap) * 4}px)` : undefined }}>{txt}</span>
          );
        })}
      </div>
    </div>
  );
};

// ---------- palabra fuerte enorme DETRÁS de la presentadora (se dibuja antes del matte) ----------
const BigBehind: React.FC<{ p: PinkyProps }> = ({ p }) => {
  const { t, frame, fps } = useT();
  const em = new Set((p.emph ?? []).map(bare));
  const pg = pageAt(p.words, t);
  // la palabra dura la página y 0,35 s más
  let word: Word | null = null;
  for (const w of p.words) if (em.has(bare(w[2])) && t >= w[0] - 0.05 && t < w[1] + 1.1) word = w;
  if (!word || !presenterVisible(p, t)) return null;
  const wi = p.words.indexOf(word);
  let txtw = fmt(word[2]).replace(/[.,]$/, "");
  if (/^\d[\d,]*$/.test(txtw) && bare(p.words[wi + 1]?.[2] ?? "") === "pesos") txtw = "$" + txtw;
  const q = enter(frame, fps, word[0] - 0.05);
  const out = interpolate(t, [word[1] + 0.9, word[1] + 1.1], [1, 0], clamp);
  const size = Math.min(400, 980 / (txtw.length * 0.6));
  void pg;
  return (
    <div style={{ position: "absolute", left: 0, right: 0, top: (txtw.includes(",") ? 270 : 350) - size * 0.55, display: "flex", justifyContent: "center", opacity: out * Math.min(1, q * 1.4) }}>
      <span style={{ fontFamily: SCRIPT, fontSize: size, lineHeight: 1.45, padding: "0 40px", whiteSpace: "nowrap", transform: `rotate(-5deg) scale(${1.18 - 0.18 * q})`, display: "inline-block",
        background: `linear-gradient(180deg, #ffffff 0%, ${BLUSH} 45%, ${PINK2} 100%)`, WebkitBackgroundClip: "text", backgroundClip: "text", WebkitTextFillColor: "transparent",
        filter: "drop-shadow(0 10px 30px rgba(214,36,143,0.5))" }}>{txtw.toLowerCase()}</span>
    </div>
  );
};

// ---------- lista en tarjetas de vidrio (ocupa el lugar del subtítulo) ----------
const ProStack: React.FC<{ o: Extract<Overlay, { type: "stack" }>; y: number }> = ({ o, y }) => {
  const { t, frame, fps } = useT();
  const alive = life(t, o.items[0][0], o.until);
  if (alive <= 0) return null;
  const longest = Math.max(...o.items.map(([, l]) => l.length));
  const fs = longest > 18 ? 44 : 52;
  const fs2 = longest > 22 ? 40 : fs;
  return (
    <div style={{ position: "absolute", top: y - 50, left: 0, right: 0, display: "flex", flexDirection: "column", alignItems: "center", gap: 14, opacity: alive }}>
      {o.items.map(([at, label], k) => {
        const q = enter(frame, fps, at - 0.03);
        return (
          <div key={k} style={{ ...GLASS, minWidth: 480, maxWidth: 1000, height: 96, borderRadius: 30, display: "flex", alignItems: "center", gap: 20, padding: "0 36px 0 22px", boxSizing: "border-box",
            opacity: Math.min(1, q * 1.6), transform: `translateY(${(1 - q) * 40}px) scale(${0.92 + 0.08 * q})` }}>
            <Chip icon="check" size={60} />
            <span style={{ ...ptxt(fs2), textShadow: "0 2px 10px rgba(80,0,50,0.35)" }}>{label}</span>
          </div>
        );
      })}
    </div>
  );
};

// ---------- precio en vidrio con brillo rosa ----------
const ProPrice: React.FC<{ o: Extract<Overlay, { type: "price" }>; y: number }> = ({ o, y }) => {
  const { t, frame, fps } = useT();
  const a = life(t, o.at, o.until);
  if (a <= 0) return null;
  const q = enter(frame, fps, o.at);
  const sh = interpolate(t, [o.at + 0.15, o.at + 0.75], [-40, 140], clamp);
  return (
    <div style={{ position: "absolute", left: 0, right: 0, top: y + 112, display: "flex", justifyContent: "center", opacity: a }}>
      <div style={{ ...GLASS, position: "relative", overflow: "hidden", height: 176, padding: "0 56px", borderRadius: 88, display: "flex", alignItems: "center", gap: 22,
        transform: `scale(${0.75 + 0.25 * q}) translateY(${(1 - q) * 30}px)` }}>
        <Chip icon="tag" size={92} />
        <span style={{ ...ptxt(124, "white", 900), letterSpacing: -4, textShadow: `0 0 20px rgba(255,92,179,0.85), 0 4px 10px rgba(90,0,50,0.35)` }}>{o.value}</span>
        <div style={{ position: "absolute", top: 0, bottom: 0, left: `${sh}%`, width: "22%", background: "linear-gradient(100deg, rgba(255,255,255,0) 0%, rgba(255,255,255,0.45) 50%, rgba(255,255,255,0) 100%)", transform: "skewX(-18deg)" }} />
      </div>
    </div>
  );
};

// ---------- URL tecleándose en barra de vidrio ----------
const ProUrl: React.FC<{ o: Extract<Overlay, { type: "url" }>; y: number }> = ({ o, y }) => {
  const { t, frame, fps } = useT();
  const a = life(t, o.at, o.until);
  if (a <= 0) return null;
  const q = enter(frame, fps, o.at);
  const full = o.text;
  const n = Math.floor(interpolate(t, [o.at + 0.2, o.at + 1.2], [0, full.length], clamp));
  const blink = n < full.length || Math.floor(t * 2.5) % 2 === 0;
  return (
    <div style={{ position: "absolute", top: y + 112, left: 0, right: 0, display: "flex", justifyContent: "center", opacity: a }}>
      <div style={{ ...GLASS, height: 104, borderRadius: 52, padding: "0 34px 0 18px", display: "flex", alignItems: "center", gap: 18, minWidth: 820, boxSizing: "border-box",
        transform: `translateY(${(1 - q) * 40}px)`, opacity: Math.min(1, q * 1.5) }}>
        <Chip icon="cart" size={70} />
        <span style={{ fontFamily: FONT, fontWeight: 700, fontSize: 44, letterSpacing: -1, color: "white", textShadow: "0 2px 10px rgba(80,0,50,0.4)", whiteSpace: "nowrap" }}>
          {full.slice(0, n)}<span style={{ color: PINK2, opacity: blink ? 1 : 0 }}>|</span>
        </span>
      </div>
    </div>
  );
};

// ---------- tarjeta flotante de vidrio junto a la cara ----------
const Card: React.FC<{ o: Extract<Overlay, { type: "card" }>; p: PinkyProps; k: number }> = ({ o, p, k }) => {
  const { t, frame, fps } = useT();
  if (t < o.at - 0.05 || t >= o.until) return null;
  const q = enter(frame, fps, o.at);
  const out = interpolate(t, [o.until - 0.16, o.until], [1, 0], clamp);
  const longW = Math.max(...o.title.split(" ").map((w) => w.length));
  const tfs = Math.min(44, Math.floor(330 / (longW * 0.74)));
  const longS = o.sub ? Math.max(...o.sub.split(" ").map((w) => w.length)) : 0;
  const sfs = Math.min(28, longS ? Math.floor(330 / (longS * 0.72)) : 28);
  const pipOn = (p.broll ?? []).some((b) => b.pip && t >= b.at && t < b.until);
  const f = faceZone(p, o.at, o.until);
  const phoneOn = (p.overlays ?? []).some((v) => v.type === "phone" && t >= v.at && t < v.until);
  const side = o.side ?? (pipOn ? "l" : k % 2 ? "l" : "r");

  const y = o.y ?? (phoneOn ? 150 : pipOn ? 760 : f ? Math.max(200, f.cy - 210) : 380);
  const dir = side === "r" ? 1 : -1;
  return (
    <div style={{ ...GLASS, position: "absolute", ...(side === "r" ? { right: 34 } : { left: 34 }), top: y + 7 * Math.sin(t * 2.2 + k), maxWidth: 560, borderRadius: 30, padding: "22px 30px 22px 20px", boxSizing: "border-box",
      display: "flex", alignItems: "center", gap: 16, opacity: out * Math.min(1, q * 1.5),
      transform: `translateX(${dir * (1 - q) * 120}px) rotate(${dir * (1.5 + 0.6 * Math.sin(t * 1.7 + k))}deg) scale(${0.9 + 0.1 * q})` }}>
      <Chip icon={o.icon} size={88} />
      <div style={{ display: "flex", flexDirection: "column", gap: 4, minWidth: 0 }}>
        <span style={{ ...ptxt(tfs), whiteSpace: o.title.length > 12 ? "normal" : "nowrap", maxWidth: 360, textShadow: "0 2px 10px rgba(80,0,50,0.4)" }}>{o.title}</span>
        {o.sub && <span style={{ ...ptxt(sfs, BLUSH, 700), whiteSpace: o.sub.length > 16 ? "normal" : "nowrap", maxWidth: 360, textShadow: "0 2px 8px rgba(80,0,50,0.45)" }}>{o.sub}</span>}
      </div>
    </div>
  );
};

// ---------- la tienda deslizándose dentro de un teléfono flotante ----------
const PH_W = 600, PH_H = 1180, PH_TOP = 220, PH_B = 16;
const Phone: React.FC<{ o: Extract<Overlay, { type: "phone" }>; clip: string; studio?: string; cutout?: string }> = ({ o, clip, studio, cutout }) => {
  const { t, frame, fps } = useT();
  if (t < o.at || t >= o.until) return null;
  const q = enter(frame, fps, o.at);
  const fadeIn = interpolate(t, [o.at, o.at + 0.14], [0, 1], clamp);
  const sw = PH_W - 2 * PH_B, sc = sw / 810;
  const y = interpolate(t, [o.at + 0.3, o.until - 0.05], [o.y0 ?? 0, o.y1 ?? 0], { ...clamp, easing: Easing.inOut(Easing.cubic) });
  return (
    <AbsoluteFill style={{ opacity: fadeIn }}>
      {/* fondo: la misma toma, desenfocada y teñida de rosa */}
      <AbsoluteFill style={{ overflow: "hidden" }}>
        {studio ? <Img src={staticFile(studio)} style={{ width: "100%", height: "100%", objectFit: "cover", transform: "scale(1.2)", filter: "blur(26px) brightness(0.7) saturate(1.1)" }} />
          : <OffthreadVideo src={staticFile(clip)} muted style={{ width: "100%", height: "100%", transform: "scale(1.2)", filter: "blur(30px) brightness(0.62) saturate(1.15)" }} />}
      </AbsoluteFill>
      <AbsoluteFill style={{ background: "linear-gradient(165deg, rgba(255,92,179,0.32) 0%, rgba(120,10,70,0.30) 55%, rgba(25,0,15,0.55) 100%)" }} />
      <div style={{ position: "absolute", left: (1080 - PH_W) / 2, top: PH_TOP, width: PH_W, height: PH_H, perspective: 1800 }}>
        <div style={{ width: "100%", height: "100%", borderRadius: 70, background: "linear-gradient(145deg, #2a2a2e, #0d0d0f)", padding: PH_B, boxSizing: "border-box",
          boxShadow: "0 50px 90px rgba(30,0,20,0.55), 0 0 0 3px rgba(255,255,255,0.14), inset 0 0 0 2px rgba(255,255,255,0.08)",
          transform: `translateY(${(1 - q) * 380 + 8 * Math.sin(t * 1.6)}px) rotateY(${-7 + 3 * Math.sin(t * 0.9)}deg) rotateX(${3 * (1 - q) + 2}deg) rotateZ(${(1 - q) * 6 + 0.8 * Math.sin(t * 1.2)}deg)` }}>
          <div style={{ position: "relative", width: "100%", height: "100%", borderRadius: 56, overflow: "hidden", background: "white" }}>
            {o.video
              ? /* v4: grabación real de la tienda (navegación con toques), nada de capturas fijas */
                <Sequence from={Math.round(o.at * fps)} layout="none">
                  <OffthreadVideo src={staticFile(o.video)} startFrom={Math.round((o.from ?? 0) * fps)} muted
                    style={{ position: "absolute", left: 0, top: 0, width: "100%", height: "100%", objectFit: "cover", objectPosition: "50% 0%" }} />
                </Sequence>
              : <Img src={staticFile(o.image!)} style={{ position: "absolute", left: 0, top: 0, width: sw, transform: `translateY(${-y * sc}px)` }} />}
            <div style={{ position: "absolute", top: 18, left: "50%", width: 150, height: 40, marginLeft: -75, borderRadius: 20, background: "#000" }} />
            <div style={{ position: "absolute", inset: 0, background: "linear-gradient(115deg, rgba(255,255,255,0.18) 0%, rgba(255,255,255,0) 35%)" }} />
          </div>
        </div>
      </div>
      {o.pip && <Pip clip={clip} b={{ at: o.at + 0.15, pip: o.pip }} D={290} X={230} Yc={1330} ring studio={studio} cutout={cutout} />}
    </AbsoluteFill>
  );
};

const PinkyPro: React.FC<PinkyProps> = (p) => {
  const { t } = useT();
  const ov = p.overlays ?? [];
  const br = (p.broll ?? []).find((b) => t >= b.at && t < b.until);
  const stackOn = ov.some((o) => o.type === "stack" && t >= o.items[0][0] && t < o.until);
  const phoneOn = ov.some((o) => o.type === "phone" && t >= o.at && t < o.until);
  const widgets = ov.filter((o) => ["price", "money", "url", "stack"].includes(o.type));
  const blockPro = (o: Overlay): [number, number] => o.type === "stack" ? [-60, o.items.length * 110 - 40] : o.type === "price" ? [-80, 310] : o.type === "url" ? [-80, 230] : blockOf(o);
  const wy = widgets.map((o) => { const [u, d] = blockPro(o); const [a, b] = widgetSpan(o); return placeY(p, a, b, u, d); });
  const activeW = widgets.findIndex((o) => { const [a, b] = widgetSpan(o); return t >= a && t < b; });
  const pg = pageAt(p.words, t);
  const urlOn = ov.some((o) => o.type === "url" && t >= o.at && t < o.until);
  const y = phoneOn ? (urlOn ? 1730 : 1590) : activeW >= 0 ? wy[activeW] : pg ? placeY(p, pg[2], pg[3], -70, 70) : p.captionY ?? 1200;
  const studioOn = !!(p.studio && p.cutout);
  const behind = (studioOn || !!p.matte) && presenterVisible(p, t);
  const emS = new Set((p.emph ?? []).map(bare));
  const bigOn = p.words.some((w) => emS.has(bare(w[2])) && t >= w[0] - 0.1 && t < w[1] + 1.15);
  // si la cifra ya va enorme detrás de la presentadora, no se repite en la píldora
  const emd = (p.emph ?? []).map((e) => e.replace(/\D/g, "")).filter(Boolean);
  const dupBig = (o: Extract<Overlay, { type: "price" }>) => !!p.matte && presenterVisible(p, o.at + 0.1) && emd.includes(o.value.replace(/\D/g, ""));
  return (
    <AbsoluteFill style={{ background: "black" }}>
      <Camera p={p}>
        {studioOn ? <StudioBg src={p.studio!} /> : <OffthreadVideo src={staticFile(p.clip)} style={{ width: "100%", height: "100%" }} />}
        {behind && <BigBehind p={p} />}
        {studioOn ? <AbsoluteFill><OffthreadVideo src={staticFile(p.cutout!)} transparent muted style={{ width: "100%", height: "100%", filter: PERSON_GRADE }} /></AbsoluteFill>
          : behind && bigOn && <AbsoluteFill><OffthreadVideo src={staticFile(p.matte!)} transparent muted style={{ width: "100%", height: "100%" }} /></AbsoluteFill>}
        {studioOn && <StudioLight />}
        {(p.broll ?? []).map((b, i) => (t >= b.at && t < b.until ? (
          <AbsoluteFill key={i} style={{ transform: `scale(${1 + 0.09 * (1 - Easing.out(Easing.cubic)(Math.min(1, (t - b.at) / 0.32)))})` }}>
            <OffthreadVideo src={staticFile(b.src)} startFrom={Math.round((b.from ?? 0) * 30)} muted style={{ width: "100%", height: "100%", objectFit: "cover" }} />
          </AbsoluteFill>
        ) : null))}
      </Camera>
      {br?.pip && <Pip clip={p.clip} b={br} ring studio={p.studio} cutout={p.cutout} />}
      {ov.map((o, i) => o.type === "globe" ? <Globe key={i} o={o} /> : o.type === "catalog" ? <Catalog key={i} o={o} /> : o.type === "phone" ? <Phone key={i} o={o} clip={p.clip} studio={p.studio} cutout={p.cutout} /> : null)}
      <AbsoluteFill style={{ background: "linear-gradient(to bottom, rgba(0,0,0,0) 58%, rgba(15,0,10,0.28) 80%, rgba(15,0,10,0.55) 100%)" }} />
      {ov.map((o, i) => {
        switch (o.type) {
          case "stack": return <ProStack key={i} o={o} y={wy[widgets.indexOf(o)]} />;
          case "price": return dupBig(o) ? null : <ProPrice key={i} o={o} y={wy[widgets.indexOf(o)]} />;
          case "money": return <Money key={i} o={o} y={wy[widgets.indexOf(o)]} />;
          case "url": return <ProUrl key={i} o={o} y={phoneOn ? 1440 : wy[widgets.indexOf(o)]} />;
          case "card": return <Card key={i} o={o} p={p} k={i} />;
          case "icon": return <Icon key={i} o={o} p={p} k={i} avoid={[y - 90, y + 90]} />;
          default: return null;
        }
      })}
      {!stackOn && <ProCaptions p={p} y={y} />}
      <SoftFlash at={p.flashes ?? []} />
    </AbsoluteFill>
  );
};

// ---------- v3: estudio (fondo de referencia del cliente) + luz cálida de lámpara ----------
const STUDIO_BG = "blur(2.5px) brightness(1.02) saturate(1.05)";
const PERSON_GRADE = "sepia(0.08) saturate(1.06) contrast(1.05) brightness(0.97) drop-shadow(10px 0 22px rgba(255,140,60,0.28))";
const StudioBg: React.FC<{ src: string }> = ({ src }) => {
  const { t } = useT();
  return <Img src={staticFile(src)} style={{ position: "absolute", width: "100%", height: "100%", objectFit: "cover", filter: STUDIO_BG,
    transform: `scale(${1.05 + 0.012 * Math.sin(t * 0.25)}) translateX(${6 * Math.sin(t * 0.18)}px)` }} />;
};
// luz de la lámpara (derecha) y relleno frío suave desde la ventana (izquierda), sobre fondo y persona
const StudioLight: React.FC = () => (
  <>
    <AbsoluteFill style={{ background: "radial-gradient(ellipse 70% 55% at 88% 58%, rgba(255,150,60,0.55) 0%, rgba(255,150,60,0) 70%)", mixBlendMode: "soft-light" }} />
    <AbsoluteFill style={{ background: "radial-gradient(ellipse 60% 70% at 5% 35%, rgba(255,225,235,0.30) 0%, rgba(255,225,235,0) 70%)", mixBlendMode: "soft-light" }} />
    <AbsoluteFill style={{ background: "radial-gradient(ellipse 85% 75% at 50% 45%, rgba(0,0,0,0) 60%, rgba(20,8,4,0.35) 100%)" }} />
  </>
);
// transición suave (en vez del destello blanco fuerte): velo cálido corto
const SoftFlash: React.FC<{ at: number[] }> = ({ at }) => {
  const { t } = useT();
  let o = 0;
  for (const c of at) { const d = t - c; if (d > -0.06 && d < 0.2) o = Math.max(o, d < 0 ? 0.3 * (1 + d / 0.06) : 0.3 * (1 - d / 0.2)); }
  return o > 0 ? <AbsoluteFill style={{ background: "#fff2ea", opacity: o }} /> : null;
};
